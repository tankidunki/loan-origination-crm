from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from customers.models import ChannelPartner, Customer


PARTNERS_DATA = [
    {
        'partner_code': 'CP-001',
        'name': 'Apex FinServe DSA',
        'partner_type': 'DSA',
        'contact_person': 'Vikram Malhotra',
        'mobile': '9820112233',
        'email': 'vikram@apexfinserve.in',
        'city': 'Mumbai',
        'commission_rate': Decimal('0.75'),
        'notes': 'High-volume Home Loan & LAP DSA covering Mumbai MMR.',
    },
    {
        'partner_code': 'CP-002',
        'name': 'Horizon Realty Builders',
        'partner_type': 'Builder',
        'contact_person': 'Sandeep Deshmukh',
        'mobile': '9822044556',
        'email': 'sales@horizonrealty.in',
        'city': 'Pune',
        'commission_rate': Decimal('0.50'),
        'notes': 'Builder tie-up for ready-to-move and under-construction Home Loans.',
    },
    {
        'partner_code': 'CP-003',
        'name': 'Kulkarni & Associates CA',
        'partner_type': 'CA / Advisor',
        'contact_person': 'CA Pradeep Kulkarni',
        'mobile': '9845099887',
        'email': 'pradeep@kulkarnica.in',
        'city': 'Bengaluru',
        'commission_rate': Decimal('0.85'),
        'notes': 'MSME and Business Loan referrals with clean ITR & GST files.',
    },
    {
        'partner_code': 'CP-004',
        'name': 'Metro PropConnect',
        'partner_type': 'Broker',
        'contact_person': 'Rohan Kapoor',
        'mobile': '9811233445',
        'email': 'rohan@metroprop.in',
        'city': 'Delhi',
        'commission_rate': Decimal('0.65'),
        'notes': 'Commercial and residential LAP cases in Delhi NCR.',
    },
    {
        'partner_code': 'CP-005',
        'name': 'FinBridge Corporate Desk',
        'partner_type': 'Corporate',
        'contact_person': 'Meera Nair',
        'mobile': '9840155667',
        'email': 'meera@finbridge.co.in',
        'city': 'Chennai',
        'commission_rate': Decimal('0.60'),
        'notes': 'Salaried employee home & personal loan tie-up.',
    },
    {
        'partner_code': 'CP-006',
        'name': 'LoanCompare Digital',
        'partner_type': 'Online',
        'contact_person': 'Arjun Bansal',
        'mobile': '9871122009',
        'email': 'leads@loancompare.in',
        'city': 'Hyderabad',
        'commission_rate': Decimal('0.90'),
        'notes': 'Digital aggregator leads for Home Loan and MSME.',
    },
    {
        'partner_code': 'CP-007',
        'name': 'Gujarat SME Advisors',
        'partner_type': 'CA / Advisor',
        'contact_person': 'Hitesh Patel',
        'mobile': '9825066778',
        'email': 'hitesh@gujaratsme.in',
        'city': 'Ahmedabad',
        'commission_rate': Decimal('0.80'),
        'notes': 'CGTMSE & collateral MSME working capital / term loans.',
    },
    {
        'partner_code': 'CP-008',
        'name': 'Client Referral Network',
        'partner_type': 'Referral',
        'contact_person': 'Ananya Joshi',
        'mobile': '9890177889',
        'email': 'referrals@heartbeatt.in',
        'city': 'Pune',
        'commission_rate': Decimal('0.25'),
        'notes': 'Past disbursed customer referrals.',
    },
]


CUSTOMER_SEED_SPECS = [
    # (name, mobile, city, loan_type, loan_amt, sanction_amt, days_ago_sanction, disb_amt, days_ago_disb, bank, lender, partner_code, status, followup_offset, remarks)
    ('Aarav Mehta', '9820411001', 'Mumbai', 'Home Loan', 6500000, 6200000, 175, 6200000, 165, 'HDFC Bank', 'HDFC Home Loans - Andheri West', 'CP-001', 'Disbursed', None, 'Full disbursement completed; original title deed lodged.'),
    ('Priya Nair', '9845122002', 'Bengaluru', 'Home Loan', 5200000, 5000000, 168, 5000000, 158, 'SBI (State Bank of India)', 'SBI RACPC Koramangala', 'CP-005', 'Disbursed', None, 'SBI Maxgain account activated.'),
    ('Rakesh Agarwal', '9811533003', 'Delhi', 'Loan Against Property', 8500000, 7800000, 162, 7800000, 152, 'ICICI Bank', 'ICICI Mortgage Desk - Connaught Place', 'CP-004', 'Disbursed', None, 'Commercial shop collateral mortgaged.'),
    ('Sonal Shah', '9825244004', 'Ahmedabad', 'MSME Loan', 4000000, 3800000, 155, 3800000, 146, 'Bank of Baroda', 'BOB MSME Hub - Navrangpura', 'CP-007', 'Disbursed', None, 'Machinery term loan under MSME scheme.'),
    ('Vikash Deshpande', '9822355005', 'Pune', 'Home Loan', 4800000, 4600000, 149, 4100000, 139, 'Axis Bank', 'Axis Loan Center - Bund Garden', 'CP-002', 'Disbursed', None, 'Builder NOC verified; tranche released.'),
    ('Kavita Iyer', '9840266006', 'Chennai', 'Loan Against Property', 7000000, 6400000, 142, 6400000, 132, 'Kotak Mahindra Bank', 'Kotak Secured Lending - Anna Nagar', 'CP-005', 'Disbursed', None, 'Residential plot LAP disbursed.'),
    ('Manish Jain', '9829177007', 'Jaipur', 'MSME Loan', 3500000, 3250000, 136, 3250000, 127, 'Punjab National Bank', 'PNB SME Branch - MI Road', 'CP-003', 'Disbursed', None, 'Working capital enhancement disbursed.'),
    ('Deepika Rao', '9849088008', 'Hyderabad', 'Home Loan', 5800000, 5500000, 130, 5500000, 120, 'LIC Housing Finance', 'LIC HFL - Banjara Hills', 'CP-006', 'Disbursed', None, 'Fixed-rate 20-year tenure.'),
    ('Suresh Reddy', '9848199009', 'Hyderabad', 'Business Loan', 2500000, 2200000, 124, 2200000, 118, 'Bajaj Finserv', 'Bajaj Business Lending - Madhapur', 'CP-006', 'Disbursed', None, 'Unsecured business expansion facility.'),
    ('Neha Kulkarni', '9823010010', 'Pune', 'Loan Against Property', 9200000, 8500000, 118, 8500000, 109, 'HDFC Bank', 'HDFC LAP Desk - Shivajinagar', 'CP-001', 'Disbursed', None, 'Industrial gala property pledged.'),
    ('Harshvardhan Singh', '9810211011', 'Delhi', 'Home Loan', 7500000, 7100000, 112, 7100000, 102, 'ICICI Bank', 'ICICI Home Finance - Nehru Place', 'CP-004', 'Disbursed', None, 'Balance transfer + top-up completed.'),
    ('Anjali Verma', '9839012012', 'Lucknow', 'Home Loan', 3200000, 3000000, 108, 3000000, 98, 'SBI (State Bank of India)', 'SBI Gomti Nagar RACPC', None, 'Disbursed', None, 'Direct walk-in customer; PMAY docs verified.'),
    ('Nitin Gadkari', '9821113013', 'Mumbai', 'MSME Loan', 6000000, 5600000, 101, 5600000, 91, 'IDFC First Bank', 'IDFC SME Credit - BKC', 'CP-001', 'Disbursed', None, 'GST turnover based term loan.'),
    ('Pooja Bansal', '9818014014', 'Delhi', 'Personal Loan', 1200000, 1100000, 96, 1100000, 90, 'HDFC Bank', 'HDFC Personal Loan - Saket', 'CP-005', 'Disbursed', None, 'Salaried corporate category A.'),
    ('Kiran Chawla', '9826015015', 'Indore', 'MSME Loan', 2800000, 2600000, 90, 2600000, 81, 'Union Bank of India', 'Union MSME Cell - Vijay Nagar', 'CP-007', 'Disbursed', None, 'CGTMSE guarantee approved.'),
    ('Bhavna Patel', '9825121021', 'Surat', 'MSME Loan', 7200000, 6800000, 60, 6800000, 52, 'Kotak Mahindra Bank', 'Kotak Commercial - Ring Road', 'CP-007', 'Disbursed', None, 'Textile loom upgrade finance.'),
    ('Omkar Shinde', '9823834034', 'Pune', 'MSME Loan', 5800000, 5400000, 14, None, None, 'IndusInd Bank', 'IndusInd SME - Baner', 'CP-003', 'Sanctioned', 3, 'Sanction letter issued; agreement signing scheduled.'),
    ('Ritika Malhotra', '9811935035', 'Delhi', 'Home Loan', 7800000, 7400000, 11, None, None, 'HDFC Bank', 'HDFC Home Loans - Vasant Kunj', 'CP-004', 'Sanctioned', 2, 'MODT appointment booked for Friday.'),
    ('Devendra Parmar', '9825836036', 'Vadodara', 'Loan Against Property', 6400000, 6000000, 9, None, None, 'ICICI Bank', 'ICICI Mortgage - Alkapuri', 'CP-007', 'Sanctioned', 4, 'Legal & technical clear; awaiting disbursement docket.'),
    ('Farhan Siddiqui', '9820539039', 'Mumbai', 'Loan Against Property', 7100000, 6600000, 4, None, None, 'Axis Bank', 'Axis LAP Center - Bandra', 'CP-001', 'Sanctioned', 3, 'Sanctioned; insurance premium confirmation pending.'),
    ('Abhishek Tiwari', '9893041041', 'Indore', 'MSME Loan', 3100000, None, None, None, None, 'IDFC First Bank', 'IDFC SME Credit - Indore', 'CP-006', 'Processing', 2, 'Credit manager PD completed; awaiting sanction note.'),
    ('Nandini Subramanian', '9840842042', 'Chennai', 'Home Loan', 6200000, None, None, None, None, 'HDFC Bank', 'HDFC Home Loans - Adyar', 'CP-005', 'Processing', 3, 'Legal verification of sale deed in progress.'),
    ('Madhuri Gokhale', '9823744044', 'Pune', 'MSME Loan', 2900000, None, None, None, None, 'Punjab National Bank', 'PNB SME - Deccan', None, 'Documents Pending', 2, '6-month GST return and stock statement awaited.'),
    ('Tejaswi Kulkarni', '9845646046', 'Bengaluru', 'Loan Against Property', 6800000, None, None, None, None, 'Kotak Mahindra Bank', 'Kotak LAP - Indiranagar', 'CP-001', 'Contacted', 3, 'Initial eligibility check done; collecting ITRs.'),
    ('Alka Srivastava', '9839548048', 'Lucknow', 'Home Loan', 3700000, None, None, None, None, 'LIC Housing Finance', 'LIC HFL - Hazratganj', 'CP-008', 'Rejected', None, 'Low CIBIL score (590); advised credit cleanup.'),
]


class Command(BaseCommand):
    help = 'Seeds 8 channel partners and 25 realistic past loan customers.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Delete existing customers and channel partners before seeding.',
        )

    def handle(self, *args, **options):
        if options['reset']:
            Customer.objects.all().delete()
            ChannelPartner.objects.all().delete()
            self.stdout.write(self.style.WARNING('Cleared existing customers and channel partners.'))

        if Customer.objects.exists() and not options['reset']:
            self.stdout.write(
                self.style.WARNING(
                    f'Database already has {Customer.objects.count()} customers. '
                    'Pass --reset to replace them.'
                )
            )
            return

        partners_by_code = {}
        for p_data in PARTNERS_DATA:
            partner, _ = ChannelPartner.objects.update_or_create(
                partner_code=p_data['partner_code'],
                defaults=p_data,
            )
            partners_by_code[partner.partner_code] = partner

        today = date.today()
        created_customers = []
        for spec in CUSTOMER_SEED_SPECS:
            (
                name,
                mobile,
                city,
                loan_type,
                loan_amt,
                sanction_amt,
                days_ago_sanction,
                disb_amt,
                days_ago_disb,
                bank_name,
                lender_name,
                partner_code,
                status,
                followup_offset,
                remarks,
            ) = spec

            sanction_date = (
                today - timedelta(days=days_ago_sanction)
                if days_ago_sanction is not None
                else None
            )
            disbursement_date = (
                today - timedelta(days=days_ago_disb)
                if days_ago_disb is not None
                else None
            )
            next_followup = (
                today + timedelta(days=followup_offset)
                if followup_offset is not None
                else None
            )

            created_customers.append(
                Customer(
                    customer_name=name,
                    mobile=mobile,
                    city=city,
                    loan_type=loan_type,
                    loan_amount=Decimal(str(loan_amt)),
                    sanction_amount=(
                        Decimal(str(sanction_amt)) if sanction_amt is not None else None
                    ),
                    sanction_date=sanction_date,
                    disbursement_amount=(
                        Decimal(str(disb_amt)) if disb_amt is not None else None
                    ),
                    disbursement_date=disbursement_date,
                    bank_name=bank_name,
                    lender_name=lender_name,
                    channel_partner=partners_by_code.get(partner_code) if partner_code else None,
                    status=status,
                    next_followup=next_followup,
                    remarks=remarks,
                )
            )

        Customer.objects.bulk_create(created_customers)
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully seeded {len(partners_by_code)} channel partners and '
                f'{len(created_customers)} past customers.'
            )
        )
