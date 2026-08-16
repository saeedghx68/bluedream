from datetime import time

from django.db import migrations


def seed_working_days(apps, schema_editor):
    WorkingDay = apps.get_model('salon', 'WorkingDay')

    schedule = [
        ('MON', time(9, 0), time(16, 0), False, 1),
        ('TUE', time(9, 0), time(18, 0), False, 2),
        ('WED', time(9, 0), time(18, 0), False, 3),
        ('THU', time(9, 0), time(18, 0), False, 4),
        ('FRI', time(9, 0), time(18, 0), False, 5),
        ('SAT', time(9, 0), time(18, 0), False, 6),
        ('SUN', None, None, True, 7),
    ]

    for day, open_time, close_time, is_closed, order in schedule:
        WorkingDay.objects.update_or_create(
            day=day,
            defaults={
                'open_time': open_time,
                'close_time': close_time,
                'is_closed': is_closed,
                'display_order': order,
            },
        )


def unseed_working_days(apps, schema_editor):
    WorkingDay = apps.get_model('salon', 'WorkingDay')
    WorkingDay.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('salon', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_working_days, unseed_working_days),
    ]
