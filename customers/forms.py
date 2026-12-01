from django import forms
from django.forms import formset_factory
from .models import ChannelPartner, Customer


class CustomerForm(forms.ModelForm):
    channel_partner_name = forms.CharField(
        required=False,
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'list': 'partner-options',
            'placeholder': 'Select or type a channel partner',
            'autocomplete': 'off',
        }),
    )

    class Meta:
        model = Customer
        fields = [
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
            'status',
            'next_followup',
            'remarks',
        ]
        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Rajesh Sharma',
            }),
            'mobile': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., 9876543210',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'customer@example.com',
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Pune',
            }),
            'loan_type': forms.Select(attrs={'class': 'form-control'}),
            'loan_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Requested amount in ₹',
            }),
            'sanction_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Sanctioned amount in ₹ (optional)',
            }),
            'sanction_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'disbursement_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Disbursed amount in ₹ (optional)',
            }),
            'disbursement_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'bank_name': forms.TextInput(attrs={
                'class': 'form-control',
                'list': 'bank-options',
                'placeholder': 'Select or type bank / NBFC name',
                'autocomplete': 'off',
            }),
            'lender_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., HDFC Home Loans - Pune / RM Amit Verma',
            }),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'next_followup': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Document status, property details, or follow-up notes...',
            }),
        }

    def __init__(self, *args, **kwargs):
        self.invalid_legacy_partner = False
        data = kwargs.get('data')
        if data and 'channel_partner_name' not in data:
            legacy_partner = data.get('channel_partner', '').strip()
            if legacy_partner:
                if legacy_partner.isdigit():
                    partner = ChannelPartner.objects.filter(pk=legacy_partner).first()
                    if partner:
                        data = data.copy()
                        data['channel_partner_name'] = partner.name
                        kwargs['data'] = data
                    else:
                        self.invalid_legacy_partner = True
                else:
                    data = data.copy()
                    data['channel_partner_name'] = legacy_partner
                    kwargs['data'] = data
        super().__init__(*args, **kwargs)
        if (
            self.instance
            and self.instance.pk
            and self.instance.channel_partner_id
            and 'channel_partner_name' not in self.initial
        ):
            self.initial['channel_partner_name'] = self.instance.channel_partner.name

    def clean(self):
        cleaned_data = super().clean()
        if self.invalid_legacy_partner:
            self.add_error(
                'channel_partner_name',
                'Select a valid channel partner.',
            )
        return cleaned_data


class DisbursementEntryForm(forms.Form):
    amount = forms.DecimalField(
        required=False,
        max_digits=15,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'placeholder': 'Disbursed amount in ₹',
        }),
    )
    disbursement_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
        }),
    )

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('disbursement_date') and cleaned_data.get('amount') is None:
            self.add_error('amount', 'Enter an amount for this disbursement date.')
        return cleaned_data


DisbursementFormSet = formset_factory(DisbursementEntryForm, extra=0)


class ChannelPartnerForm(forms.ModelForm):
    class Meta:
        model = ChannelPartner
        fields = [
            'name',
            'partner_code',
            'partner_type',
            'contact_person',
            'mobile',
            'email',
            'city',
            'commission_rate',
            'is_active',
            'notes',
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Apex FinServe DSA',
            }),
            'partner_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Auto-generated if left blank (e.g., CP-009)',
            }),
            'partner_type': forms.Select(attrs={'class': 'form-control'}),
            'contact_person': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Primary contact person',
            }),
            'mobile': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '10-digit mobile number',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'partner@example.com',
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Mumbai',
            }),
            'commission_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'e.g., 0.75',
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Payout terms, coverage area, special notes...',
            }),
        }


class CSVImportForm(forms.Form):
    csv_file = forms.FileField(
        label='CSV File (.csv)',
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.csv,text/csv',
        }),
    )
    update_existing = forms.BooleanField(
        required=False,
        initial=False,
        label='Update existing customer if Customer Name + Mobile already exists',
        widget=forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
    )
