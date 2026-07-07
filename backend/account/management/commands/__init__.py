from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.db import transaction


class Command(BaseCommand):
    help = "Create the Admin group with all permissions"

    @transaction.atomic
    def handle(self, *args, **options):
        group, created = Group.objects.get_or_create(name="Admin")

        permissions = Permission.objects.all()

        group.permissions.set(permissions)

        if created:
            self.stdout.write(self.style.SUCCESS("Admin group created successfully."))
        else:
            self.stdout.write(
                self.style.WARNING("Admin group already exists. Permissions updated.")
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Assigned {permissions.count()} permissions to Admin group."
            )
        )
