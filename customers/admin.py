import csv
from django.contrib import admin
from django.db.models import Count, Sum
from django.http import HttpResponse
from .models import ChannelPartner, Customer, Disbursement


@admin.register(ChannelPartner)
class ChannelPartnerAdmin(admin.ModelAdmin):
    list_display = (
        'partner_code',
        'name',
        'partner_type',
        'contact_person',
        'mobile',
        'city',
        'commission_rate',
        'customer_count',
        'total_sanctioned',
        'is_active',
    )
    search_fields = ('partner_code', 'name', 'contact_person', 'mobile', 'city')
    list_filter = ('partner_type', 'is_active', 'city')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _customer_count=Count('customers'),
            _total_sanctioned=Sum('customers__sanction_amount'),
        )

    @admin.display(description='Loans', ordering='_customer_count')
    def customer_count(self, obj):
        return obj._customer_count

    @admin.display(description='Sanctioned Total', ordering='_total_sanctioned')
    def total_sanctioned(self, obj):
        return obj._total_sanctioned or 0


class DisbursementInline(admin.TabularInline):
    model = Disbursement
    extra = 1


@admin.action(description='Export selected customers to CSV')
def export_customers_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="customers_export.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Customer Name',
        'Mobile',
        'Email',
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
    for customer in queryset.select_related('channel_partner'):
        writer.writerow([
            customer.customer_name,
            customer.mobile,
            customer.email,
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


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        'customer_name',
        'mobile',
        'email',
        'city',
        'loan_type',
        'loan_amount',
        'sanction_amount',
        'sanction_date',
        'disbursement_amount',
        'disbursement_date',
        'bank_name',
        'lender_name',
        'channel_partner',
        'status',
        'next_followup',
    )
    list_select_related = ('channel_partner',)
    search_fields = (
        'customer_name',
        'mobile',
        'email',
        'city',
        'bank_name',
        'lender_name',
        'channel_partner__name',
    )
    list_filter = (
        'loan_type',
        'status',
        'bank_name',
        'channel_partner',
    )
    date_hierarchy = 'sanction_date'
    inlines = [DisbursementInline]
    actions = [export_customers_csv]

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)
        if formset.model is Disbursement:
            form.instance.sync_disbursement_totals()
