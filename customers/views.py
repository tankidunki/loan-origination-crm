import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .forms import (
    CSVImportForm,
    ChannelPartnerForm,
    CustomerForm,
    DisbursementFormSet,
)
from .models import (
    BANK_CHOICES,
    ChannelPartner,
    Customer,
    Disbursement,
    LenderMaster,
)


def _bank_choices():
    standard_names = {name.casefold() for name in BANK_CHOICES}
    custom_names = LenderMaster.objects.order_by('name').values_list('name', flat=True)
    return BANK_CHOICES + [
        name for name in custom_names if name.casefold() not in standard_names
    ]


def _filtered_customers(request):
    """Apply search and filter query parameters to the Customer queryset."""
    qs = Customer.objects.select_related('channel_partner').all()
    q = request.GET.get('q', '').strip()
    loan_type = request.GET.get('loan_type', '').strip()
    status = request.GET.get('status', '').strip()
    bank = request.GET.get('bank', '').strip()
    partner_id = request.GET.get('partner', '').strip()
    created_date_value = request.GET.get('created_date', '').strip()
    try:
        created_date = parse_date(created_date_value) if created_date_value else None
    except ValueError:
        created_date = None
    date_filter_error = bool(created_date_value and created_date is None)

    if q:
        qs = qs.filter(
            Q(customer_name__icontains=q)
            | Q(mobile__icontains=q)
            | Q(city__icontains=q)
            | Q(bank_name__icontains=q)
            | Q(lender_name__icontains=q)
            | Q(channel_partner__name__icontains=q)
            | Q(remarks__icontains=q)
        )
    if loan_type:
        qs = qs.filter(loan_type=loan_type)
    if status:
        qs = qs.filter(status=status)
    if bank:
        qs = qs.filter(bank_name__iexact=bank)
    if partner_id:
        if partner_id == 'direct':
            qs = qs.filter(channel_partner__isnull=True)
        elif partner_id.isdigit():
            qs = qs.filter(channel_partner_id=int(partner_id))
    if not date_filter_error:
        if created_date:
            qs = qs.filter(created_at__date=created_date)

    filters = {
        'q': q,
        'loan_type': loan_type,
        'status': status,
        'bank': bank,
        'partner': partner_id,
        'created_date': created_date_value,
    }
    return qs, filters, date_filter_error


@login_required
def customer_list(request):
    qs, filters, date_filter_error = _filtered_customers(request)
    aggregates = qs.aggregate(
        total_requested=Sum('loan_amount'),
        total_sanctioned=Sum('sanction_amount'),
        total_disbursed=Sum('disbursement_amount'),
    )
    sanctioned_count = qs.filter(status__in=['Sanctioned', 'Disbursed']).count()
    in_pipeline_count = qs.filter(
        status__in=['New Lead', 'Contacted', 'Documents Pending', 'Processing']
    ).count()

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    db_banks = list(
        Customer.objects.exclude(bank_name='')
        .values_list('bank_name', flat=True)
        .distinct()
        .order_by('bank_name')
    )
    bank_options = sorted(set(_bank_choices()) | set(db_banks), key=str.casefold)

    context = {
        'active_tab': 'customers',
        'page_obj': page_obj,
        'total_count': paginator.count,
        'total_requested': aggregates['total_requested'] or Decimal('0'),
        'total_sanctioned': aggregates['total_sanctioned'] or Decimal('0'),
        'total_disbursed': aggregates['total_disbursed'] or Decimal('0'),
        'sanctioned_count': sanctioned_count,
        'in_pipeline_count': in_pipeline_count,
        'filters': filters,
        'date_filter_error': date_filter_error,
        'loan_types': [c[0] for c in Customer.LOAN_TYPES],
        'statuses': [c[0] for c in Customer.STATUS_CHOICES],
        'bank_options': bank_options,
        'partners': ChannelPartner.objects.all(),
        'has_active_filters': any(filters.values()),
    }
    return render(request, 'customers/customer_list.html', context)


@login_required
def customer_detail(request, pk):
    customer = get_object_or_404(
        Customer.objects.select_related('channel_partner'),
        pk=pk,
    )
    if request.method == 'POST':
        new_status = request.POST.get('status', '').strip()
        next_followup = request.POST.get('next_followup', '').strip()
        remarks = request.POST.get('remarks', '').strip()
        valid_statuses = {c[0] for c in Customer.STATUS_CHOICES}
        if new_status in valid_statuses:
            customer.status = new_status
        customer.next_followup = next_followup or None
        customer.remarks = remarks
        customer.save()
        messages.success(request, f'Updated status for {customer.customer_name}.')
        return redirect('customer_detail', pk=customer.pk)

    return render(request, 'customers/customer_detail.html', {
        'active_tab': 'customers',
        'customer': customer,
        'statuses': [c[0] for c in Customer.STATUS_CHOICES],
    })


@login_required
def customer_create(request):
    initial_disbursements = [{}]
    has_disbursement_formset = (
        request.method == 'POST' and 'disbursements-TOTAL_FORMS' in request.POST
    )
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if has_disbursement_formset:
            disbursement_formset = DisbursementFormSet(
                request.POST,
                prefix='disbursements',
                initial=initial_disbursements,
            )
        else:
            disbursement_formset = DisbursementFormSet(
                prefix='disbursements',
                initial=initial_disbursements,
            )
        disbursements_valid = (
            not has_disbursement_formset or disbursement_formset.is_valid()
        )
        if form.is_valid() and disbursements_valid:
            with transaction.atomic():
                customer = _save_customer(form)
                if has_disbursement_formset:
                    rows = [
                        entry.cleaned_data
                        for entry in disbursement_formset.forms
                        if entry.cleaned_data.get('amount') is not None
                    ]
                else:
                    amount = form.cleaned_data.get('disbursement_amount')
                    rows = (
                        [{
                            'amount': amount,
                            'disbursement_date': form.cleaned_data.get('disbursement_date'),
                        }]
                        if amount is not None
                        else []
                    )
                _save_disbursements(customer, rows)
            messages.success(request, f'Added customer "{customer.customer_name}".')
            return redirect('customer_list')
    else:
        initial = {}
        partner_id = request.GET.get('partner')
        if partner_id and partner_id.isdigit():
            partner = ChannelPartner.objects.filter(pk=partner_id).first()
            if partner:
                initial['channel_partner_name'] = partner.name
        form = CustomerForm(initial=initial)
        disbursement_formset = DisbursementFormSet(
            prefix='disbursements',
            initial=initial_disbursements,
        )

    return render(request, 'customers/customer_form.html', {
        'active_tab': 'customers',
        'form': form,
        'disbursement_formset': disbursement_formset,
        'bank_choices': _bank_choices(),
        'partner_names': ChannelPartner.objects.values_list('name', flat=True),
        'title': 'Add New Customer / Loan Case',
        'submit_label': 'Save Customer',
    })


@login_required
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    initial_disbursements = list(
        customer.disbursements.values('amount', 'disbursement_date')
    )
    if not initial_disbursements and customer.disbursement_amount is not None:
        initial_disbursements = [{
            'amount': customer.disbursement_amount,
            'disbursement_date': customer.disbursement_date,
        }]
    if not initial_disbursements:
        initial_disbursements = [{}]
    has_disbursement_formset = (
        request.method == 'POST' and 'disbursements-TOTAL_FORMS' in request.POST
    )
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if has_disbursement_formset:
            disbursement_formset = DisbursementFormSet(
                request.POST,
                prefix='disbursements',
                initial=initial_disbursements,
            )
        else:
            disbursement_formset = DisbursementFormSet(
                prefix='disbursements',
                initial=initial_disbursements,
            )
        disbursements_valid = (
            not has_disbursement_formset or disbursement_formset.is_valid()
        )
        if form.is_valid() and disbursements_valid:
            with transaction.atomic():
                customer = _save_customer(form)
                if has_disbursement_formset:
                    rows = [
                        entry.cleaned_data
                        for entry in disbursement_formset.forms
                        if entry.cleaned_data.get('amount') is not None
                    ]
                else:
                    amount = form.cleaned_data.get('disbursement_amount')
                    rows = (
                        [{
                            'amount': amount,
                            'disbursement_date': form.cleaned_data.get('disbursement_date'),
                        }]
                        if amount is not None
                        else []
                    )
                _save_disbursements(customer, rows)
            messages.success(request, f'Updated customer "{customer.customer_name}".')
            return redirect('customer_detail', pk=customer.pk)
    else:
        form = CustomerForm(instance=customer)
        disbursement_formset = DisbursementFormSet(
            prefix='disbursements',
            initial=initial_disbursements,
        )

    return render(request, 'customers/customer_form.html', {
        'active_tab': 'customers',
        'form': form,
        'disbursement_formset': disbursement_formset,
        'bank_choices': _bank_choices(),
        'partner_names': ChannelPartner.objects.values_list('name', flat=True),
        'customer': customer,
        'title': f'Edit Customer: {customer.customer_name}',
        'submit_label': 'Update Customer',
    })


def _save_customer(form):
    customer = form.save(commit=False)
    partner_name = form.cleaned_data['channel_partner_name'].strip()
    if partner_name:
        partner = ChannelPartner.objects.filter(name__iexact=partner_name).first()
        if partner is None:
            partner = ChannelPartner.objects.create(name=partner_name)
        customer.channel_partner = partner
    else:
        customer.channel_partner = None
    customer.save()
    form.save_m2m()
    return customer


def _save_disbursements(customer, rows):
    existing = list(customer.disbursements.all())
    for index, row in enumerate(rows):
        if index < len(existing):
            disbursement = existing[index]
            disbursement.amount = row['amount']
            disbursement.disbursement_date = row['disbursement_date']
            disbursement.save(update_fields=['amount', 'disbursement_date'])
        else:
            Disbursement.objects.create(
                customer=customer,
                amount=row['amount'],
                disbursement_date=row['disbursement_date'],
            )

    for disbursement in existing[len(rows):]:
        disbursement.delete()

    customer.sync_disbursement_totals()


@login_required
def lender_masters(request):
    return render(request, 'customers/lender_masters.html', {
        'active_tab': 'lenders',
        'bank_choices': _bank_choices(),
        'custom_bank_names': set(
            LenderMaster.objects.values_list('name', flat=True)
        ),
    })


@login_required
@require_POST
def lender_master_create(request):
    name = request.POST.get('name', '').strip()
    if not name:
        return JsonResponse({'error': 'Enter a bank or NBFC name.'}, status=400)
    if len(name) > 100:
        return JsonResponse(
            {'error': 'Bank or NBFC names must be 100 characters or fewer.'},
            status=400,
        )

    standard_name = next(
        (choice for choice in BANK_CHOICES if choice.casefold() == name.casefold()),
        None,
    )
    existing = LenderMaster.objects.filter(name__iexact=name).first()
    if standard_name:
        return JsonResponse({'name': standard_name, 'created': False})
    if existing:
        return JsonResponse({'name': existing.name, 'created': False})

    lender = LenderMaster.objects.create(name=name)
    return JsonResponse({'name': lender.name, 'created': True})


@login_required
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        name = customer.customer_name
        customer.delete()
        messages.success(request, f'Deleted customer "{name}".')
        return redirect('customer_list')
    return render(request, 'customers/confirm_delete.html', {
        'active_tab': 'customers',
        'object_type': 'Customer',
        'object_name': customer.customer_name,
        'cancel_url': 'customer_list',
    })


@login_required
def partner_list(request):
    q = request.GET.get('q', '').strip()
    partner_type = request.GET.get('partner_type', '').strip()
    status_filter = request.GET.get('active', '').strip()

    partners = ChannelPartner.objects.annotate(
        loan_count=Count('customers'),
        sanctioned_count=Count(
            'customers',
            filter=Q(customers__status__in=['Sanctioned', 'Disbursed']),
        ),
        total_requested=Sum('customers__loan_amount'),
        total_sanctioned=Sum('customers__sanction_amount'),
        total_disbursed=Sum('customers__disbursement_amount'),
    )

    if q:
        partners = partners.filter(
            Q(name__icontains=q)
            | Q(partner_code__icontains=q)
            | Q(contact_person__icontains=q)
            | Q(mobile__icontains=q)
            | Q(city__icontains=q)
        )
    if partner_type:
        partners = partners.filter(partner_type=partner_type)
    if status_filter == 'active':
        partners = partners.filter(is_active=True)
    elif status_filter == 'inactive':
        partners = partners.filter(is_active=False)

    all_partner_stats = Customer.objects.filter(channel_partner__isnull=False).aggregate(
        sourced_loans=Count('id'),
        sourced_sanctioned=Sum('sanction_amount'),
        sourced_disbursed=Sum('disbursement_amount'),
    )

    context = {
        'active_tab': 'partners',
        'partners': partners,
        'partner_types': [c[0] for c in ChannelPartner.PARTNER_TYPES],
        'total_partners': ChannelPartner.objects.count(),
        'active_partners': ChannelPartner.objects.filter(is_active=True).count(),
        'sourced_loans': all_partner_stats['sourced_loans'] or 0,
        'sourced_sanctioned': all_partner_stats['sourced_sanctioned'] or Decimal('0'),
        'sourced_disbursed': all_partner_stats['sourced_disbursed'] or Decimal('0'),
        'direct_loans_count': Customer.objects.filter(channel_partner__isnull=True).count(),
        'filters': {
            'q': q,
            'partner_type': partner_type,
            'active': status_filter,
        },
    }
    return render(request, 'customers/partner_list.html', context)


@login_required
def partner_create(request):
    if request.method == 'POST':
        form = ChannelPartnerForm(request.POST)
        if form.is_valid():
            partner = form.save()
            messages.success(request, f'Added channel partner "{partner.name}".')
            return redirect('partner_list')
    else:
        form = ChannelPartnerForm()

    return render(request, 'customers/partner_form.html', {
        'active_tab': 'partners',
        'form': form,
        'title': 'Add Channel Partner',
        'submit_label': 'Save Partner',
    })


@login_required
def partner_edit(request, pk):
    partner = get_object_or_404(ChannelPartner, pk=pk)
    if request.method == 'POST':
        form = ChannelPartnerForm(request.POST, instance=partner)
        if form.is_valid():
            partner = form.save()
            messages.success(request, f'Updated channel partner "{partner.name}".')
            return redirect('partner_list')
    else:
        form = ChannelPartnerForm(instance=partner)

    return render(request, 'customers/partner_form.html', {
        'active_tab': 'partners',
        'form': form,
        'partner': partner,
        'title': f'Edit Channel Partner: {partner.name}',
        'submit_label': 'Update Partner',
    })


@login_required
def partner_delete(request, pk):
    partner = get_object_or_404(ChannelPartner, pk=pk)
    if request.method == 'POST':
        name = partner.name
        partner.delete()
        messages.success(
            request,
            f'Deleted channel partner "{name}". Linked customer records were kept as Direct.',
        )
        return redirect('partner_list')
    return render(request, 'customers/confirm_delete.html', {
        'active_tab': 'partners',
        'object_type': 'Channel Partner',
        'object_name': f'{partner.name} ({partner.partner_code})',
        'cancel_url': 'partner_list',
    })


@login_required
def banks_analytics(request):
    bank_rows = (
        Customer.objects.values('bank_name')
        .annotate(
            total_cases=Count('id'),
            approved_cases=Count('id', filter=Q(status__in=['Sanctioned', 'Disbursed'])),
            total_requested=Sum('loan_amount'),
            total_sanctioned=Sum('sanction_amount'),
            total_disbursed=Sum('disbursement_amount'),
        )
        .order_by('-total_cases', 'bank_name')
    )

    loan_type_rows = (
        Customer.objects.values('loan_type')
        .annotate(
            total_cases=Count('id'),
            approved_cases=Count('id', filter=Q(status__in=['Sanctioned', 'Disbursed'])),
            total_requested=Sum('loan_amount'),
            total_sanctioned=Sum('sanction_amount'),
            total_disbursed=Sum('disbursement_amount'),
        )
        .order_by('-total_cases')
    )

    status_rows = (
        Customer.objects.values('status')
        .annotate(
            total_cases=Count('id'),
            total_requested=Sum('loan_amount'),
            total_sanctioned=Sum('sanction_amount'),
            total_disbursed=Sum('disbursement_amount'),
        )
        .order_by('-total_cases')
    )

    return render(request, 'customers/banks_analytics.html', {
        'active_tab': 'banks',
        'bank_rows': bank_rows,
        'loan_type_rows': loan_type_rows,
        'status_rows': status_rows,
    })


@login_required
def export_customers_csv(request):
    qs, _, _ = _filtered_customers(request)
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="heartbeatt_customers_database.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Customer Name',
        'Mobile',
        'City',
        'Loan Type',
        'Loan Amount',
        'Sanction Amount',
        'Sanction Date',
        'Disbursement Amount',
        'Disbursement Date',
        'Bank Name',
        'Lender Name',
        'Channel Partner',
        'Status',
        'Next Followup',
        'Remarks',
    ])
    for customer in qs:
        writer.writerow([
            customer.customer_name,
            customer.mobile,
            customer.city,
            customer.loan_type,
            customer.loan_amount,
            customer.sanction_amount or '',
            customer.sanction_date.isoformat() if customer.sanction_date else '',
            customer.disbursement_amount or '',
            customer.disbursement_date.isoformat() if customer.disbursement_date else '',
            customer.bank_name,
            customer.lender_name,
            customer.channel_partner.name if customer.channel_partner else '',
            customer.status,
            customer.next_followup.isoformat() if customer.next_followup else '',
            customer.remarks,
        ])
    return response


@login_required
def download_sample_csv(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="sample_customers_template.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Customer Name',
        'Mobile',
        'City',
        'Loan Type',
        'Loan Amount',
        'Sanction Amount',
        'Sanction Date',
        'Disbursement Amount',
        'Disbursement Date',
        'Bank Name',
        'Lender Name',
        'Channel Partner',
        'Status',
        'Next Followup',
        'Remarks',
    ])
    writer.writerow([
        'Aarav Mehta',
        '9876543210',
        'Mumbai',
        'Home Loan',
        '4500000',
        '4200000',
        '2026-08-15',
        '4200000',
        '2026-08-25',
        'HDFC Bank',
        'HDFC Home Loans - Andheri',
        'Apex FinServe DSA',
        'Disbursed',
        '',
        'Disbursed in full',
    ])
    writer.writerow([
        'Neha Kulkarni',
        '9823011223',
        'Pune',
        'Loan Against Property',
        '6000000',
        '5500000',
        '2026-09-20',
        '',
        '',
        'ICICI Bank',
        'ICICI Mortgage Desk - Shivajinagar',
        'Kulkarni & Associates CA',
        'Sanctioned',
        '2026-12-05',
        'Property valuation completed',
    ])
    return response


def _parse_decimal(raw_value):
    cleaned = (raw_value or '').replace(',', '').replace('₹', '').strip()
    if not cleaned:
        return None
    return Decimal(cleaned)


def _parse_date(raw_value):
    cleaned = (raw_value or '').strip()
    if not cleaned:
        return None
    for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%Y/%m/%d'):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    raise ValueError(f'Invalid date "{cleaned}" (use YYYY-MM-DD or DD-MM-YYYY)')


def _normalize_header(header):
    return header.strip().lower().replace(' ', '_').replace('-', '_')


@login_required
def import_customers_csv(request):
    errors = []
    if request.method == 'POST':
        form = CSVImportForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data['csv_file']
            update_existing = form.cleaned_data['update_existing']
            try:
                decoded = uploaded.read().decode('utf-8-sig')
            except UnicodeDecodeError:
                decoded = uploaded.read().decode('latin-1')

            reader = csv.DictReader(io.StringIO(decoded))
            if not reader.fieldnames:
                messages.error(request, 'The uploaded CSV file is empty or missing headers.')
                return redirect('import_customers_csv')

            valid_loan_types = {c[0].lower(): c[0] for c in Customer.LOAN_TYPES}
            valid_statuses = {c[0].lower(): c[0] for c in Customer.STATUS_CHOICES}

            created_count = 0
            updated_count = 0

            for idx, raw_row in enumerate(reader, start=2):
                row = {_normalize_header(k): (v or '').strip() for k, v in raw_row.items() if k}
                name = row.get('customer_name') or row.get('name', '')
                mobile = row.get('mobile') or row.get('phone', '')
                city = row.get('city', '')
                if not name or not mobile:
                    errors.append(f'Row {idx}: Customer Name and Mobile are required.')
                    continue

                raw_loan_type = row.get('loan_type', 'Home Loan')
                loan_type = valid_loan_types.get(raw_loan_type.lower())
                if not loan_type:
                    loan_type = 'Home Loan'

                raw_status = row.get('status', 'New Lead')
                status = valid_statuses.get(raw_status.lower(), 'New Lead')

                try:
                    loan_amount = _parse_decimal(row.get('loan_amount'))
                    if loan_amount is None:
                        raise InvalidOperation('Missing loan amount')
                    sanction_amount = _parse_decimal(row.get('sanction_amount'))
                    sanction_date = _parse_date(row.get('sanction_date'))
                    disbursement_amount = _parse_decimal(row.get('disbursement_amount'))
                    disbursement_date = _parse_date(row.get('disbursement_date'))
                    next_followup = _parse_date(row.get('next_followup'))
                except (InvalidOperation, ValueError) as exc:
                    errors.append(f'Row {idx} ({name}): {exc}')
                    continue

                partner = None
                partner_name = row.get('channel_partner') or row.get('partner', '')
                if partner_name:
                    partner = ChannelPartner.objects.filter(
                        Q(name__iexact=partner_name) | Q(partner_code__iexact=partner_name)
                    ).first()
                    if not partner:
                        partner = ChannelPartner.objects.create(
                            name=partner_name,
                            partner_type='DSA',
                        )

                defaults = {
                    'city': city or 'Unknown',
                    'loan_type': loan_type,
                    'loan_amount': loan_amount,
                    'sanction_amount': sanction_amount,
                    'sanction_date': sanction_date,
                    'disbursement_amount': disbursement_amount,
                    'disbursement_date': disbursement_date,
                    'bank_name': row.get('bank_name', ''),
                    'lender_name': row.get('lender_name', ''),
                    'channel_partner': partner,
                    'status': status,
                    'next_followup': next_followup,
                    'remarks': row.get('remarks', ''),
                }

                if update_existing:
                    existing = Customer.objects.filter(
                        customer_name__iexact=name,
                        mobile=mobile,
                    ).first()
                    if existing:
                        for field, value in defaults.items():
                            setattr(existing, field, value)
                        existing.save()
                        updated_count += 1
                        continue

                Customer.objects.create(
                    customer_name=name,
                    mobile=mobile,
                    **defaults,
                )
                created_count += 1

            if created_count or updated_count:
                messages.success(
                    request,
                    f'CSV import complete: {created_count} created, {updated_count} updated.',
                )
            if not errors and (created_count or updated_count):
                return redirect('customer_list')
    else:
        form = CSVImportForm()

    return render(request, 'customers/import_csv.html', {
        'active_tab': 'customers',
        'form': form,
        'errors': errors,
    })
