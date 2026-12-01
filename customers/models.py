from django.db import models


BANK_CHOICES = [
    'HDFC Bank',
    'SBI (State Bank of India)',
    'ICICI Bank',
    'Axis Bank',
    'Kotak Mahindra Bank',
    'Bank of Baroda',
    'Punjab National Bank',
    'IDFC First Bank',
    'Yes Bank',
    'Union Bank of India',
    'Canara Bank',
    'IndusInd Bank',
    'Bajaj Finserv',
    'Tata Capital',
    'LIC Housing Finance',
    'PNB Housing Finance',
    'Aditya Birla Finance',
    'L&T Finance',
    'Piramal Finance',
]


class ChannelPartner(models.Model):
    PARTNER_TYPES = [
        ('DSA', 'DSA (Direct Sales Agent)'),
        ('Builder', 'Builder / Developer'),
        ('CA / Advisor', 'CA / Financial Advisor'),
        ('Broker', 'Property / Loan Broker'),
        ('Corporate', 'Corporate Tie-up'),
        ('Online', 'Online / Digital Channel'),
        ('Direct', 'Direct / Walk-in'),
        ('Referral', 'Customer Referral'),
    ]

    name = models.CharField(max_length=150)
    partner_code = models.CharField(max_length=30, unique=True, blank=True)
    partner_type = models.CharField(
        max_length=40,
        choices=PARTNER_TYPES,
        default='DSA',
    )
    contact_person = models.CharField(max_length=120, blank=True)
    mobile = models.CharField(max_length=15, blank=True)
    email = models.EmailField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Payout commission percentage (%)',
    )
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.partner_code:
            last_id = (
                ChannelPartner.objects.order_by('-id')
                .values_list('id', flat=True)
                .first()
                or 0
            )
            seq = last_id + 1
            candidate = f'CP-{seq:03d}'
            while ChannelPartner.objects.filter(partner_code=candidate).exclude(pk=self.pk).exists():
                seq += 1
                candidate = f'CP-{seq:03d}'
            self.partner_code = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} ({self.partner_type})'


class LenderMaster(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Customer(models.Model):
    LOAN_TYPES = [
        ('Home Loan', 'Home Loan'),
        ('Loan Against Property', 'Loan Against Property'),
        ('MSME Loan', 'MSME Loan'),
        ('Business Loan', 'Business Loan'),
        ('Personal Loan', 'Personal Loan'),
    ]

    STATUS_CHOICES = [
        ('New Lead', 'New Lead'),
        ('Contacted', 'Contacted'),
        ('Documents Pending', 'Documents Pending'),
        ('Processing', 'Processing'),
        ('Sanctioned', 'Sanctioned'),
        ('Disbursed', 'Disbursed'),
        ('Rejected', 'Rejected'),
    ]

    customer_name = models.CharField(max_length=150)
    mobile = models.CharField(max_length=15)

    email = models.EmailField(blank=True, null=True)
    
    city = models.CharField(max_length=100)
    loan_type = models.CharField(
        max_length=40,
        choices=LOAN_TYPES,
    )
    loan_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        help_text='Requested loan amount',
    )
    sanction_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
    )
    sanction_date = models.DateField(
        null=True,
        blank=True,
    )
    disbursement_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
    )
    disbursement_date = models.DateField(
        null=True,
        blank=True,
    )
    bank_name = models.CharField(
        max_length=100,
        blank=True,
    )
    lender_name = models.CharField(
        max_length=150,
        blank=True,
        help_text='Specific lender / NBFC / branch or relationship manager',
    )
    channel_partner = models.ForeignKey(
        ChannelPartner,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers',
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='New Lead',
    )
    next_followup = models.DateField(
        null=True,
        blank=True,
    )
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def sync_disbursement_totals(self):
        """Sync cached total disbursement amount and latest date from tranches."""
        tranches = list(self.disbursements.all())
        if tranches:
            self.disbursement_amount = sum(t.amount for t in tranches)
            dated = [t.disbursement_date for t in tranches if t.disbursement_date]
            self.disbursement_date = max(dated) if dated else None
            self.save(update_fields=['disbursement_amount', 'disbursement_date'])
        else:
            if self.disbursement_amount is not None or self.disbursement_date is not None:
                self.disbursement_amount = None
                self.disbursement_date = None
                self.save(update_fields=['disbursement_amount', 'disbursement_date'])

    def __str__(self):
        return self.customer_name


class Disbursement(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='disbursements',
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    disbursement_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.customer.customer_name} - {self.amount}'
