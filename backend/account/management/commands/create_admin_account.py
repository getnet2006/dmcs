from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

User = get_user_model()


class Command(BaseCommand):
    help = "Create an admin account and assign it to the Admin group."

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING("Create Admin Account"))

        username = input("Username: ").strip()

        if User.objects.filter(username=username).exists():
            raise CommandError(f"User '{username}' already exists.")

        first_name = input("First name: ").strip()
        last_name = input("Last name: ").strip()

        while True:
            password = getpass("Password: ")
            password2 = getpass("Password (again): ")

            if password != password2:
                self.stderr.write("Error: Your passwords didn't match.")
                continue

            if not password:
                self.stderr.write("Error: Password cannot be empty.")
                continue

            break

        try:
            admin_group = Group.objects.get(name="Admin")
        except Group.DoesNotExist:
            raise CommandError(
                "Admin group does not exist. "
                "Run 'python manage.py create_admin_group' first."
            )

        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=first_name,
            last_name=last_name,
            is_staff=True,
            must_change_password=True,
        )

        user.groups.add(admin_group)

        self.stdout.write(
            self.style.SUCCESS(f"\nAdmin account '{username}' created successfully.")
        )
