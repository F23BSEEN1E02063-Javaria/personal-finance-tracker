from celery import shared_task
import pandas as pd
from io import StringIO
from django.core.mail import send_mail
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from django.contrib.auth.models import User
from django.db.models import Sum

from tracker.models import Transaction, Category, RecurringTransaction, Budget
from tracker.ml_utils import train_and_predict_category


@shared_task
def process_csv_import_async(user_id, csv_data_str):
    try:
        user = User.objects.get(id=user_id)
        df = pd.read_csv(StringIO(csv_data_str))

        required_cols = ['date', 'amount', 'description', 'type']
        if not all(col in df.columns for col in required_cols):
            return "Failed: File columns structure does not match target headers list criteria."

        for _, row in df.iterrows():
            desc = str(row['description'])
            amount = float(row['amount'])
            tx_type = str(row['type']).upper()
            tx_date = pd.to_datetime(row['date']).date()

            predicted_result = train_and_predict_category(user, desc)
            category_obj = None

            if isinstance(predicted_result, int):
                category_obj = Category.objects.filter(id=predicted_result).first()
            elif isinstance(predicted_result, str):
                category_obj, _ = Category.objects.get_or_create(
                    user=user, name=predicted_result, type=tx_type
                )

            Transaction.objects.create(
                user=user, category=category_obj, amount=amount,
                type=tx_type, description=desc, date=tx_date
            )
        return f"Completed: Successfully categorized and saved {len(df)} transactions in background."
    except Exception as e:
        return f"Background task crashed error logs: {str(e)}"


@shared_task
def process_recurring_transactions():
    today = timezone.now().date()
    due_txs = RecurringTransaction.objects.filter(is_active=True, next_run_date__lte=today)

    for rt in due_txs:
        Transaction.objects.create(
            user=rt.user, category=rt.category, amount=rt.amount,
            currency=rt.currency, type=rt.type,
            description=f"Automated Billing Subscription: {rt.description or ''}",
            date=today
        )

        if rt.interval == 'DAILY':
            rt.next_run_date += relativedelta(days=1)
        elif rt.interval == 'WEEKLY':
            rt.next_run_date += relativedelta(weeks=1)
        elif rt.interval == 'MONTHLY':
            rt.next_run_date += relativedelta(months=1)
        elif rt.interval == 'YEARLY':
            rt.next_run_date += relativedelta(years=1)

        rt.save()


@shared_task
def check_budgets_and_alert():
    active_budgets = Budget.objects.filter(is_alert_sent=False)

    for b in active_budgets:
        total_spent = Transaction.objects.filter(
            user=b.user, category=b.category, type='EXPENSE',
            date__range=[b.start_date, b.end_date]
        ).aggregate(total_sum=Sum('amount'))['total_sum'] or 0.00

        b.spent_amount = total_spent
        b.save()

        if b.spent_amount > b.limit_amount:
            send_mail(
                subject=f"⚠️ Budget Alert: Allocation Overspent on {b.category.name}",
                message=f"Hi {b.user.username.title()},\nYou have crossed your set budget limit of {b.limit_amount} for '{b.category.name}'. Current spending: {b.spent_amount}.",
                from_email='alerts@financemanager.com',
                recipient_list=[b.user.email],
                fail_silently=True,
            )
            b.is_alert_sent = True
            b.save()
