"""Add clearly identified, non-login demonstration profiles for the defense."""

from datetime import time

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from clinic.management.commands.seed_demo import DOCTORS, DOCTOR_SERVICE_KEYS, PATIENTS, SERVICE_CATALOG
from clinic.models import (
    Doctor, DoctorPatientCard, DoctorWorkplace, MedicalService,
    PatientRecordEntry, Profile, WorkSchedule,
)


EXTRA_PATIENTS = [
    ('Оксана', 'Гончаренко'), ('Павло', 'Захарченко'), ('Ніна', 'Кравчук'),
    ('Денис', 'Гордієнко'), ('Людмила', 'Семенюк'),
]
PATIENT_NAMES = PATIENTS + EXTRA_PATIENTS
DOCTOR_PREFIX = 'defense_doctor_'
PATIENT_PREFIX = 'defense_patient_'


class Command(BaseCommand):
    help = 'Створює 5 демонстраційних лікарів і 30 пацієнтів без фото, цін та прийомів.'

    @transaction.atomic
    def handle(self, *args, **options):
        doctors = []
        for index, (first, last, specialty) in enumerate(DOCTORS[:5], 1):
            username = f'{DOCTOR_PREFIX}{index:02d}'
            user, _ = User.objects.get_or_create(username=username)
            user.first_name, user.last_name, user.email = first, last, ''
            user.is_active = True
            user.set_unusable_password()
            user.save()
            phone = f'+3809801{index:05d}'
            Profile.objects.update_or_create(user=user, defaults={
                'role': Profile.ROLE_DOCTOR, 'phone': phone, 'photo': '',
            })
            doctor, _ = Doctor.objects.update_or_create(user=user, defaults={
                'specialization': specialty, 'phone': phone, 'photo': '', 'photo_url': '',
                'description': (
                    f'{specialty}. Демонстраційний профіль для презентації сайту; '
                    'досвід і дані лікаря є вигаданими.'
                ),
            })
            workplace, _ = DoctorWorkplace.objects.update_or_create(
                doctor=doctor, name='OrthoSmile — Нікополь', defaults={
                    'city': 'Нікополь', 'address': 'вул. Шевченка, 200',
                },
            )
            for weekday in range(5):
                WorkSchedule.objects.update_or_create(doctor=doctor, weekday=weekday, defaults={
                    'workplace': workplace, 'city': workplace.city, 'address': workplace.address,
                    'start_time': time(9 + index % 2), 'end_time': time(16 + index % 2),
                    'slot_minutes': 30, 'break_start_time': time(13),
                    'break_duration_minutes': 30, 'is_working': True,
                })
            for order, key in enumerate(DOCTOR_SERVICE_KEYS[index - 1]):
                name, _, description = SERVICE_CATALOG[key]
                if key == 'implant':
                    description = 'Огляд, планування та встановлення дентального імпланта за індивідуальним планом.'
                MedicalService.objects.update_or_create(doctor=doctor, name=name, defaults={
                    'approximate_price': None, 'description': description,
                    'sort_order': order, 'is_patient_selectable': True,
                })
            doctors.append(doctor)

        for index, (first, last) in enumerate(PATIENT_NAMES, 1):
            username = f'{PATIENT_PREFIX}{index:02d}'
            user, _ = User.objects.get_or_create(username=username)
            user.first_name, user.last_name, user.email = first, last, ''
            user.is_active = True
            user.set_unusable_password()
            user.save()
            phone = f'+3809901{index:05d}'
            Profile.objects.update_or_create(user=user, defaults={
                'role': Profile.ROLE_PATIENT, 'phone': phone, 'photo': '',
                'age': 20 + index % 45,
            })
            assigned = [doctors[(index - 1) % len(doctors)]]
            if index % 3 == 0:
                assigned.append(doctors[index % len(doctors)])
            for doctor in assigned:
                card, _ = DoctorPatientCard.objects.update_or_create(
                    doctor=doctor, patient=user, defaults={
                        'patient_first_name': first, 'patient_last_name': last,
                        'patient_phone': phone, 'patient_email': '',
                        'notes': 'Демонстраційна картка. Відомості вигадані для презентації.',
                    },
                )
                PatientRecordEntry.objects.update_or_create(
                    card=card, title='Демонстраційний огляд', defaults={
                        'doctor': doctor, 'created_by': doctor.user,
                        'kind': PatientRecordEntry.KIND_EXAMINATION,
                        'details': 'Приклад запису після профілактичного огляду. Це вигадані дані.',
                        'recommendations': 'Регулярна домашня гігієна та плановий огляд.',
                    },
                )
        self.stdout.write(self.style.SUCCESS(
            f'Готово: {len(doctors)} лікарів, {len(PATIENT_NAMES)} пацієнтів, '
            '40 карток із записами; без фото, цін і прийомів.'
        ))
