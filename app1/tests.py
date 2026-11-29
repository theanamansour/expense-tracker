import datetime
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase

from .models import Expense

# Create your tests here.


class AccountTests(TestCase):

    def test_register(self):
        response = self.client.post('/register/', {
            'username': 'sleiman',
            'email': 'sleiman@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertRedirects(response, '/')
        self.assertTrue(User.objects.filter(username='sleiman', email='sleiman@example.com').exists())

    def test_register_needs_email(self):
        self.client.post('/register/', {'username': 'sleiman', 'password1': 'StrongPass123!', 'password2': 'StrongPass123!'})
        self.assertFalse(User.objects.filter(username='sleiman').exists())

    def test_login_logout_and_profile(self):
        User.objects.create_user(username='sleiman', email='sleiman@example.com', password='StrongPass123!')

        response = self.client.post('/login/', {'username': 'sleiman', 'password': 'wrongpass'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

        response = self.client.post('/login/', {'username': 'sleiman', 'password': 'StrongPass123!'})
        self.assertRedirects(response, '/')

        response = self.client.get('/profile/')
        self.assertContains(response, 'sleiman@example.com')

        self.client.post('/logout/')
        response = self.client.get('/profile/')
        self.assertRedirects(response, '/login/?next=/profile/')

    def test_register_email_must_be_new(self):
        User.objects.create_user(username='first', email='sleiman@example.com', password='StrongPass123!')
        response = self.client.post('/register/', {'username': 'second', 'email': 'SLEIMAN@example.com', 'password1': 'StrongPass123!', 'password2': 'StrongPass123!'})
        self.assertContains(response, 'An account with this email already exists.')
        self.assertFalse(User.objects.filter(username='second').exists())

    def test_live_username_check(self):
        User.objects.create_user(username='sleiman', password='StrongPass123!')
        response = self.client.post('/register/check_field/', {'field': 'username', 'username': 'Sleiman'})
        self.assertEqual(response.json()['errors'], ['A user with that username already exists.'])
        response = self.client.post('/register/check_field/', {'field': 'username', 'username': 'newuser'})
        self.assertEqual(response.json()['errors'], [])
        response = self.client.post('/register/check_field/', {'field': 'username', 'username': 'bad name!'})
        self.assertEqual(len(response.json()['errors']), 1)

    def test_live_email_check(self):
        response = self.client.post('/register/check_field/', {'field': 'email', 'email': 'not-an-email'})
        self.assertEqual(response.json()['errors'], ['Enter a valid email address.'])
        response = self.client.post('/register/check_field/', {'field': 'email', 'email': 'new@example.com'})
        self.assertEqual(response.json()['errors'], [])

    def test_live_password_check(self):
        response = self.client.post('/register/check_password/', {'password1': '123', 'username': 'sleiman'})
        rules = response.json()['rules']
        self.assertEqual(len(rules), 4)
        self.assertFalse(all(rule['passed'] for rule in rules))
        response = self.client.post('/register/check_password/', {'password1': 'StrongPass123!', 'username': 'sleiman'})
        self.assertTrue(all(rule['passed'] for rule in response.json()['rules']))
        response = self.client.get('/register/check_password/')
        self.assertEqual(response.status_code, 405)

    def test_weak_password_error_is_under_password_field(self):
        response = self.client.post('/register/', {'username': 'sleiman', 'email': 'sleiman@example.com', 'password1': '12345678', 'password2': '12345678'})
        self.assertIn('This password is entirely numeric.', response.context['form'].errors['password1'])
        self.assertFalse(User.objects.filter(username='sleiman').exists())

    def test_login_goes_back_to_wanted_page(self):
        User.objects.create_user(username='sleiman', password='StrongPass123!')
        response = self.client.post('/login/?next=/profile/', {'username': 'sleiman', 'password': 'StrongPass123!'})
        self.assertRedirects(response, '/profile/')

    def test_login_ignores_outside_next_link(self):
        User.objects.create_user(username='sleiman', password='StrongPass123!')
        response = self.client.post('/login/?next=https://evil.com/', {'username': 'sleiman', 'password': 'StrongPass123!'})
        self.assertRedirects(response, '/')

    def test_pages_need_login(self):
        for url in ['/', '/profile/', '/add_expense/', '/expense_history/', '/edit_expense/1/', '/delete_expense/1/']:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith('/login/'))


class ExpenseTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='sleiman', password='StrongPass123!')
        self.other_user = User.objects.create_user(username='other', password='StrongPass123!')
        self.client.login(username='sleiman', password='StrongPass123!')

    def test_pages_work_with_no_expenses(self):
        for url in ['/', '/profile/', '/add_expense/', '/expense_history/']:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)

    def test_all_categories_in_form(self):
        response = self.client.get('/add_expense/')
        for category in ['Food', 'Transport', 'Bills', 'Shopping', 'Entertainment', 'Other']:
            self.assertContains(response, '<option value="' + category + '">')

    def test_add_expense(self):
        response = self.client.post('/add_expense/', {'amount': '12.50', 'category': 'Food', 'description': 'Lunch', 'date': '2026-10-01'})
        self.assertRedirects(response, '/expense_history/')
        expense = Expense.objects.get(description='Lunch')
        self.assertEqual(expense.user, self.user)
        self.assertEqual(expense.amount, Decimal('12.50'))

    def test_invalid_expenses_are_not_saved(self):
        bad_inputs = [
            {'amount': '-5', 'category': 'Food', 'description': 'Negative', 'date': '2026-10-01'},
            {'amount': '0', 'category': 'Food', 'description': 'Zero', 'date': '2026-10-01'},
            {'amount': 'abc', 'category': 'Food', 'description': 'Text', 'date': '2026-10-01'},
            {'amount': '5', 'category': 'Cars', 'description': 'Wrong category', 'date': '2026-10-01'},
            {'amount': '5', 'category': 'Food', 'description': 'Wrong date', 'date': '2026-13-45'},
            {'amount': '5', 'category': 'Food', 'description': '', 'date': '2026-10-01'},
        ]
        for data in bad_inputs:
            response = self.client.post('/add_expense/', data)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(Expense.objects.count(), 0)

    def test_edit_expense(self):
        expense = Expense.objects.create(user=self.user, amount=10, category='Food', description='Lunch', date=datetime.date(2026, 10, 1))
        response = self.client.post('/edit_expense/' + str(expense.id) + '/', {'amount': '20.00', 'category': 'Bills', 'description': 'Phone bill', 'date': '2026-10-02'})
        self.assertRedirects(response, '/expense_history/')
        expense.refresh_from_db()
        self.assertEqual(expense.amount, Decimal('20.00'))
        self.assertEqual(expense.category, 'Bills')
        self.assertEqual(expense.date, datetime.date(2026, 10, 2))

    def test_delete_expense(self):
        expense = Expense.objects.create(user=self.user, amount=10, category='Food', description='Lunch', date=datetime.date(2026, 10, 1))
        response = self.client.get('/delete_expense/' + str(expense.id) + '/')
        self.assertContains(response, 'Are you sure')
        self.assertTrue(Expense.objects.filter(id=expense.id).exists())

        response = self.client.post('/delete_expense/' + str(expense.id) + '/')
        self.assertRedirects(response, '/expense_history/')
        self.assertFalse(Expense.objects.filter(id=expense.id).exists())

    def test_description_examples_and_dollar_sign_in_form(self):
        response = self.client.get('/add_expense/')
        self.assertContains(response, '<option value="" selected>Choose a category</option>')
        self.assertContains(response, '<span class="input-group-text">$</span>')

    def test_more_invalid_expenses(self):
        bad_inputs = [
            {'amount': '5.555', 'category': 'Food', 'description': 'Decimals', 'date': '2026-10-01'},
            {'amount': '999999999', 'category': 'Food', 'description': 'Too big', 'date': '2026-10-01'},
            {'amount': '5', 'category': 'Food', 'description': '   ', 'date': '2026-10-01'},
            {'amount': '5', 'category': '', 'description': 'No category', 'date': '2026-10-01'},
        ]
        for data in bad_inputs:
            response = self.client.post('/add_expense/', data)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(Expense.objects.count(), 0)
        response = self.client.post('/add_expense/', {'amount': '', 'category': '', 'description': '', 'date': ''})
        for message in ['Please enter an amount.', 'Please choose a category.', 'Please enter a description.', 'Please choose a date.']:
            self.assertContains(response, message)

    def test_cannot_touch_other_users_expenses(self):
        other_expense = Expense.objects.create(user=self.other_user, amount=99, category='Food', description='Not mine', date=datetime.date(2026, 10, 1))

        response = self.client.get('/expense_history/')
        self.assertNotContains(response, 'Not mine')
        response = self.client.get('/')
        self.assertNotContains(response, 'Not mine')

        response = self.client.get('/edit_expense/' + str(other_expense.id) + '/')
        self.assertEqual(response.status_code, 404)
        response = self.client.post('/edit_expense/' + str(other_expense.id) + '/', {'amount': '1', 'category': 'Food', 'description': 'Changed', 'date': '2026-10-01'})
        self.assertEqual(response.status_code, 404)
        response = self.client.post('/delete_expense/' + str(other_expense.id) + '/')
        self.assertEqual(response.status_code, 404)

        other_expense.refresh_from_db()
        self.assertEqual(other_expense.description, 'Not mine')


class DashboardAndFilterTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='sleiman', password='StrongPass123!')
        other_user = User.objects.create_user(username='other', password='StrongPass123!')
        self.client.login(username='sleiman', password='StrongPass123!')

        today = datetime.date.today()
        self.today = today
        self.last_month = today.replace(day=1) - datetime.timedelta(days=1)

        Expense.objects.create(user=self.user, amount=Decimal('10.25'), category='Food', description='Lunch', date=today)
        Expense.objects.create(user=self.user, amount=Decimal('30.00'), category='Bills', description='Internet', date=today)
        Expense.objects.create(user=self.user, amount=Decimal('5.50'), category='Food', description='Coffee', date=self.last_month)
        Expense.objects.create(user=self.user, amount=Decimal('100.00'), category='Shopping', description='Shoes', date=self.last_month)
        Expense.objects.create(user=other_user, amount=Decimal('500.00'), category='Food', description='Other user food', date=today)

    def test_dashboard_totals(self):
        response = self.client.get('/')
        self.assertEqual(response.context['month_total'], Decimal('40.25'))
        self.assertEqual(response.context['all_time_total'], Decimal('145.75'))

        totals = {}
        for row in response.context['category_totals']:
            totals[row['name']] = (row['this_month'], row['all_time'])
        self.assertEqual(len(totals), 6)
        self.assertEqual(totals['Food'], (Decimal('10.25'), Decimal('15.75')))
        self.assertEqual(totals['Bills'], (Decimal('30.00'), Decimal('30.00')))
        self.assertEqual(totals['Shopping'], (0, Decimal('100.00')))
        self.assertEqual(totals['Transport'], (0, 0))

    def test_dashboard_recent_and_monthly_summary(self):
        response = self.client.get('/')
        recent = list(response.context['recent_expenses'])
        self.assertEqual(len(recent), 4)
        self.assertEqual(recent[0].date, self.today)

        summary = list(response.context['monthly_summary'])
        self.assertEqual(len(summary), 2)
        self.assertEqual(summary[0]['month'], self.today.replace(day=1))
        self.assertEqual(summary[0]['total'], Decimal('40.25'))
        self.assertEqual(summary[0]['count'], 2)
        self.assertEqual(summary[1]['month'], self.last_month.replace(day=1))
        self.assertEqual(summary[1]['total'], Decimal('105.50'))
        self.assertEqual(summary[1]['count'], 2)

    def get_descriptions(self, filters):
        response = self.client.get('/expense_history/', filters)
        descriptions = []
        for expense in response.context['expenses']:
            descriptions.append(expense.description)
        return sorted(descriptions)

    def test_no_filter_shows_only_my_expenses(self):
        self.assertEqual(self.get_descriptions({}), ['Coffee', 'Internet', 'Lunch', 'Shoes'])

    def test_filter_by_category(self):
        self.assertEqual(self.get_descriptions({'category': 'Food'}), ['Coffee', 'Lunch'])

    def test_filter_by_date(self):
        self.assertEqual(self.get_descriptions({'start_date': self.today.replace(day=1)}), ['Internet', 'Lunch'])
        self.assertEqual(self.get_descriptions({'end_date': self.last_month}), ['Coffee', 'Shoes'])

    def test_filter_by_amount(self):
        self.assertEqual(self.get_descriptions({'min_amount': '10.25', 'max_amount': '30'}), ['Internet', 'Lunch'])

    def test_amounts_are_shown_in_dollars(self):
        Expense.objects.create(user=self.user, amount=Decimal('1500.00'), category='Bills', description='Rent', date=self.today)
        response = self.client.get('/expense_history/')
        self.assertContains(response, '$10.25')
        self.assertContains(response, '$1,500.00')
        self.assertContains(response, '$1,645.75')

    def test_upcoming_expenses(self):
        next_week = self.today + datetime.timedelta(days=7)
        Expense.objects.create(user=self.user, amount=Decimal('450.00'), category='Bills', description='Rent', date=next_week)

        # not counted in the dashboard totals, but listed as upcoming
        response = self.client.get('/')
        self.assertEqual(response.context['month_total'], Decimal('40.25'))
        self.assertEqual(response.context['all_time_total'], Decimal('145.75'))
        self.assertEqual(response.context['upcoming_total'], Decimal('450.00'))
        self.assertEqual([e.description for e in response.context['upcoming_expenses']], ['Rent'])
        self.assertNotIn('Rent', [e.description for e in response.context['recent_expenses']])
        self.assertContains(response, 'Upcoming')

        # listed in the history with an Upcoming tag, and kept out of the "total spent"
        response = self.client.get('/expense_history/')
        self.assertContains(response, 'Rent <span class="badge badge-upcoming">')
        self.assertEqual(response.context['total'], Decimal('145.75'))
        self.assertEqual(response.context['upcoming_total'], Decimal('450.00'))

        response = self.client.get('/profile/')
        self.assertEqual(response.context['total_spent'], Decimal('145.75'))
        self.assertEqual(response.context['upcoming_total'], Decimal('450.00'))

    def test_expense_dated_today_is_not_upcoming(self):
        expense = Expense.objects.get(description='Lunch')
        self.assertFalse(expense.is_upcoming)
        expense.date = self.today + datetime.timedelta(days=1)
        self.assertTrue(expense.is_upcoming)

    def test_combined_filters(self):
        filters = {'category': 'Food', 'start_date': self.today.replace(day=1), 'min_amount': '10'}
        self.assertEqual(self.get_descriptions(filters), ['Lunch'])

    def test_invalid_filters(self):
        response = self.client.get('/expense_history/', {'min_amount': '50', 'max_amount': '10'})
        self.assertContains(response, 'Min Amount cannot be bigger than Max Amount.')
        response = self.client.get('/expense_history/', {'start_date': '2026-10-10', 'end_date': '2026-10-01'})
        self.assertEqual(response.status_code, 200)
        response = self.client.get('/expense_history/', {'min_amount': 'abc', 'category': 'Cars'})
        self.assertEqual(response.status_code, 200)
