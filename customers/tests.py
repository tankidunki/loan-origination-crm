import io
from datetime import date, datetime
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import ChannelPartner, Customer, LenderMaster


class LoanDatabaseTests(TestCase):
    def setUp(self):
        # Normal non-staff user
        self.normal_user = User.objects.create_user(
            username='teamuser',
            password='SafeTestPassword123!',
            is_staff=False,
            is_superuser=False,
        )
        self.partner = ChannelPartner.objects.create(
            name='Test FinServe DSA',
            partner_type='DSA',
            contact_person='Ramesh',
            mobile='9800011122',
            city='Pune',
            commission_rate=Decimal('0.75'),
        )
        self.customer = Customer.objects.create(
            customer_name='Suresh Patil',
            mobile='9876500001',
            city='Pune',
            loan_type='Loan Against Property',
            loan_amount=Decimal('5000000.00'),
            sanction_amount=Decimal('4600000.00'),
            sanction_date=date(2026, 10, 15),
            disbursement_amount=Decimal('4500000.00'),
            disbursement_date=date(2026, 10, 28),
            bank_name='HDFC Bank',
            lender_name='HDFC LAP Desk',
            channel_partner=self.partner,
            status='Disbursed',
            remarks='Approved smoothly',
        )

    def test_unauthenticated_redirects_to_login_and_normal_user_can_login(self):
        unauth_resp = self.client.get(reverse('customer_list'))
        self.assertRedirects(unauth_resp, f"{reverse('login')}?next={reverse('customer_list')}")

        login_page = self.client.get(reverse('login'))
        self.assertEqual(login_page.status_code, 200)
        self.assertContains(login_page, 'Heartbeatt Advisors Pvt Ltd')

        login_resp = self.client.post(
            reverse('login'),
            {'username': 'teamuser', 'password': 'SafeTestPassword123!'},
        )
        self.assertRedirects(login_resp, reverse('customer_list'))

        home_resp = self.client.get(reverse('customer_list'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'Heartbeatt Advisors Pvt Ltd')
        self.assertContains(home_resp, 'Logout')

    def test_partner_auto_code_generated(self):
        self.assertTrue(self.partner.partner_code.startswith('CP-'))

    def test_customer_list_and_filters(self):
        self.client.force_login(self.normal_user)
        response = self.client.get(reverse('customer_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Suresh Patil')
        self.assertContains(response, 'Loan Against Property')
        self.assertContains(response, 'Test FinServe DSA')

        filtered = self.client.get(
            reverse('customer_list'),
            {'bank': 'HDFC Bank', 'partner': self.partner.id},
        )
        self.assertEqual(filtered.status_code, 200)
        self.assertContains(filtered, 'Suresh Patil')

        empty = self.client.get(reverse('customer_list'), {'loan_type': 'MSME Loan'})
        self.assertEqual(empty.status_code, 200)
        self.assertNotContains(empty, 'Suresh Patil')

    def test_customer_list_filters_by_added_date(self):
        self.client.force_login(self.normal_user)
        Customer.objects.filter(pk=self.customer.pk).update(
            created_at=timezone.make_aware(datetime(2026, 1, 15, 12, 0))
        )
        recent_customer = Customer.objects.create(
            customer_name='Recent Customer',
            mobile='9876500012',
            city='Pune',
            loan_type='Home Loan',
            loan_amount=Decimal('2000000.00'),
        )
        Customer.objects.filter(pk=recent_customer.pk).update(
            created_at=timezone.make_aware(datetime(2026, 2, 15, 12, 0))
        )

        response = self.client.get(
            reverse('customer_list'),
            {'created_date': '2026-02-15'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Date Added')
        self.assertContains(response, 'Recent Customer')
        self.assertNotContains(response, 'Suresh Patil')

        invalid_date = self.client.get(
            reverse('customer_list'),
            {'created_date': '2026-02-30'},
        )
        self.assertContains(
            invalid_date,
            'Enter a valid Date Added value.',
        )

    def test_customer_crud_with_disbursement_and_quick_update(self):
        self.client.force_login(self.normal_user)
        create_resp = self.client.post(
            reverse('customer_create'),
            {
                'customer_name': 'Meena Joshi',
                'mobile': '9811122233',
                'city': 'Mumbai',
                'loan_type': 'MSME Loan',
                'loan_amount': '3500000',
                'sanction_amount': '3200000',
                'sanction_date': '2026-11-01',
                'disbursement_amount': '3150000',
                'disbursement_date': '2026-11-12',
                'bank_name': 'Bank of Baroda',
                'lender_name': 'BOB SME Hub',
                'channel_partner': self.partner.id,
                'status': 'Disbursed',
                'remarks': 'Disbursed',
            },
        )
        self.assertRedirects(create_resp, reverse('customer_list'))
        meena = Customer.objects.get(customer_name='Meena Joshi')
        self.assertEqual(meena.sanction_amount, Decimal('3200000.00'))
        self.assertEqual(meena.disbursement_amount, Decimal('3150000.00'))
        self.assertEqual(meena.disbursement_date, date(2026, 11, 12))

        detail_resp = self.client.post(
            reverse('customer_detail', args=[self.customer.pk]),
            {
                'status': 'Disbursed',
                'next_followup': '',
                'remarks': 'Disbursement done',
            },
        )
        self.assertRedirects(detail_resp, reverse('customer_detail', args=[self.customer.pk]))
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.remarks, 'Disbursement done')

    def test_customer_form_saves_email_and_multiple_disbursements(self):
        self.client.force_login(self.normal_user)
        form_page = self.client.get(reverse('customer_create'))
        self.assertContains(form_page, 'Email Address')
        self.assertContains(form_page, 'loan-amount-words')
        self.assertContains(form_page, 'sanction-amount-words')
        self.assertContains(form_page, 'disbursement-amount-words')
        self.assertContains(form_page, '+ Add another disbursement')
        self.assertContains(form_page, 'remove-disbursement')
        self.assertContains(form_page, 'Discard entry')

        response = self.client.post(
            reverse('customer_create'),
            {
                'customer_name': 'Nisha Kulkarni',
                'mobile': '9822233344',
                'email': 'nisha@example.com',
                'city': 'Pune',
                'loan_type': 'Home Loan',
                'loan_amount': '2500000',
                'status': 'Disbursed',
                'disbursements-TOTAL_FORMS': '2',
                'disbursements-INITIAL_FORMS': '1',
                'disbursements-MIN_NUM_FORMS': '0',
                'disbursements-MAX_NUM_FORMS': '1000',
                'disbursements-0-amount': '1000000',
                'disbursements-0-disbursement_date': '2026-11-10',
                'disbursements-1-amount': '500000',
                'disbursements-1-disbursement_date': '2026-11-20',
            },
        )
        self.assertRedirects(response, reverse('customer_list'))
        nisha = Customer.objects.get(customer_name='Nisha Kulkarni')
        self.assertEqual(nisha.email, 'nisha@example.com')
        self.assertEqual(nisha.disbursement_amount, Decimal('1500000.00'))
        self.assertEqual(nisha.disbursement_date, date(2026, 11, 20))
        self.assertEqual(nisha.disbursements.count(), 2)

        edit_response = self.client.post(
            reverse('customer_edit', args=[nisha.pk]),
            {
                'customer_name': 'Nisha Kulkarni',
                'mobile': '9822233344',
                'email': 'nisha.updated@example.com',
                'city': 'Pune',
                'loan_type': 'Home Loan',
                'loan_amount': '2500000',
                'status': 'Disbursed',
                'disbursements-TOTAL_FORMS': '2',
                'disbursements-INITIAL_FORMS': '2',
                'disbursements-MIN_NUM_FORMS': '0',
                'disbursements-MAX_NUM_FORMS': '1000',
                'disbursements-0-amount': '900000',
                'disbursements-0-disbursement_date': '2026-11-10',
                'disbursements-1-amount': '700000',
                'disbursements-1-disbursement_date': '2026-11-20',
            },
        )
        self.assertRedirects(edit_response, reverse('customer_detail', args=[nisha.pk]))
        nisha.refresh_from_db()
        self.assertEqual(nisha.email, 'nisha.updated@example.com')
        self.assertEqual(nisha.disbursement_amount, Decimal('1600000.00'))
        self.assertEqual(nisha.disbursements.count(), 2)

    def test_partners_and_banks_views(self):
        self.client.force_login(self.normal_user)
        partners_resp = self.client.get(reverse('partner_list'))
        self.assertEqual(partners_resp.status_code, 200)
        self.assertContains(partners_resp, 'Test FinServe DSA')

        banks_resp = self.client.get(reverse('banks_analytics'))
        self.assertEqual(banks_resp.status_code, 200)
        self.assertContains(banks_resp, 'HDFC Bank')

    def test_manual_partner_and_lender_master_autosave_endpoint(self):
        self.client.force_login(self.normal_user)
        form_page = self.client.get(reverse('customer_create'))
        self.assertContains(form_page, 'Add New Bank')
        self.assertContains(form_page, 'Lender Masters')
        self.assertNotContains(form_page, 'Add New Partner')

        customer_response = self.client.post(
            reverse('customer_create'),
            {
                'customer_name': 'Asha Mehta',
                'mobile': '9812345678',
                'city': 'Mumbai',
                'loan_type': 'Home Loan',
                'loan_amount': '1800000',
                'status': 'Processing',
                'channel_partner_name': 'Asha Referral Group',
                'disbursements-TOTAL_FORMS': '1',
                'disbursements-INITIAL_FORMS': '1',
                'disbursements-MIN_NUM_FORMS': '0',
                'disbursements-MAX_NUM_FORMS': '1000',
                'disbursements-0-amount': '',
                'disbursements-0-disbursement_date': '',
            },
        )
        self.assertRedirects(customer_response, reverse('customer_list'))
        asha = Customer.objects.get(customer_name='Asha Mehta')
        self.assertEqual(asha.channel_partner.name, 'Asha Referral Group')

        save_response = self.client.post(
            reverse('lender_master_create'),
            {'name': 'Example Finance'},
        )
        self.assertEqual(save_response.status_code, 200)
        self.assertTrue(save_response.json()['created'])
        self.assertTrue(LenderMaster.objects.filter(name='Example Finance').exists())

        duplicate_response = self.client.post(
            reverse('lender_master_create'),
            {'name': 'example finance'},
        )
        self.assertEqual(duplicate_response.status_code, 200)
        self.assertFalse(duplicate_response.json()['created'])

        updated_form = self.client.get(reverse('customer_create'))
        self.assertContains(updated_form, 'value="Example Finance"')
        masters_page = self.client.get(reverse('lender_masters'))
        self.assertContains(masters_page, 'Example Finance')
        self.assertContains(masters_page, 'bank-autosave-status')

    def test_csv_export_and_import_with_disbursement(self):
        self.client.force_login(self.normal_user)
        export_resp = self.client.get(reverse('export_customers_csv'))
        self.assertEqual(export_resp.status_code, 200)
        decoded_export = export_resp.content.decode('utf-8-sig')
        self.assertIn('Disbursement Amount', decoded_export)
        self.assertIn('Suresh Patil', decoded_export)

        sample_resp = self.client.get(reverse('download_sample_csv'))
        self.assertEqual(sample_resp.status_code, 200)

        csv_body = (
            'Customer Name,Mobile,City,Loan Type,Loan Amount,Sanction Amount,Sanction Date,Disbursement Amount,Disbursement Date,Bank Name,Lender Name,Channel Partner,Status,Next Followup,Remarks\n'
            'Anita Rao,9899001122,Bengaluru,Home Loan,4000000,3800000,2026-10-20,3800000,2026-10-30,ICICI Bank,ICICI Indiranagar,New Builder Partner,Disbursed,,Disbursed cleanly\n'
        ).encode('utf-8')
        upload = SimpleUploadedFile('customers.csv', csv_body, content_type='text/csv')
        import_resp = self.client.post(
            reverse('import_customers_csv'),
            {'csv_file': upload},
        )
        self.assertRedirects(import_resp, reverse('customer_list'))
        anita = Customer.objects.get(customer_name='Anita Rao')
        self.assertEqual(anita.disbursement_amount, Decimal('3800000.00'))
        self.assertEqual(anita.disbursement_date, date(2026, 10, 30))
        self.assertEqual(anita.channel_partner.name, 'New Builder Partner')

    def test_seed_command_creates_25_customers(self):
        out = io.StringIO()
        call_command('seed_loan_data', '--reset', stdout=out)
        self.assertEqual(Customer.objects.count(), 25)
        self.assertEqual(ChannelPartner.objects.count(), 8)
