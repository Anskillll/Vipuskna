from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from .management.commands.seed_defense_demo import DOCTOR_PREFIX, PATIENT_PREFIX
from .models import Appointment, Doctor, DoctorPatientCard, MedicalService, PatientRecordEntry, Profile, WorkSchedule


class DefenseDemoSeedTests(TestCase):
    def test_seed_is_repeatable_and_has_no_prices_photos_or_appointments(self):
        call_command('seed_defense_demo', verbosity=0)
        call_command('seed_defense_demo', verbosity=0)

        doctors = Doctor.objects.filter(user__username__startswith=DOCTOR_PREFIX)
        patients = User.objects.filter(username__startswith=PATIENT_PREFIX)
        cards = DoctorPatientCard.objects.filter(patient__in=patients)
        self.assertEqual(doctors.count(), 5)
        self.assertEqual(patients.count(), 30)
        self.assertEqual(cards.count(), 40)
        self.assertEqual(PatientRecordEntry.objects.filter(card__in=cards).count(), 40)
        self.assertEqual(WorkSchedule.objects.filter(doctor__in=doctors).count(), 25)
        self.assertEqual(MedicalService.objects.filter(doctor__in=doctors).count(), 30)
        self.assertFalse(MedicalService.objects.filter(doctor__in=doctors, approximate_price__isnull=False).exists())
        self.assertFalse(Appointment.objects.filter(patient__in=patients).exists())
        self.assertTrue(all(not user.has_usable_password() for user in patients))
        self.assertFalse(Profile.objects.filter(user__in=patients).exclude(photo='').exists())
        self.assertFalse(doctors.exclude(photo='').exists())
