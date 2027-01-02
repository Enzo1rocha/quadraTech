from django.contrib.postgres.fields import ArrayField
from django.db import models
import uuid


class ClassShift(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    MORNING = 'MORNING'
    AFTERNOON = 'AFTERNOON'
    EVENING = 'EVENING'
    INTEGRAL = 'INTEGRAL'

    SHIFT_CHOICES = (
        (MORNING, 'Manhã'),
        (AFTERNOON, 'Tarde'),
        (EVENING, 'Noite'),
        (INTEGRAL, 'Integral'),
    )

    name = models.CharField(max_length=20, choices=SHIFT_CHOICES, default=MORNING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return self.name


class WeekDay(models.TextChoices):
    MON = 'MON', 'Segunda'
    TUE = 'TUE', 'Terça'
    WED = 'WED', 'Quarta'
    THU = 'THU', 'Quinta'
    FRI = 'FRI', 'Sexta'
    SAT = 'SAT', 'Sábado'
    SUN = 'SUN', 'Domingo'


class Class(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    acronym_and_year = models.CharField(max_length=30)
    course_name = models.CharField(max_length=100)
    number_of_students = models.IntegerField()

    # Turno opcional (SRS RF-CLS-03, RN-33)
    shift = models.ForeignKey(
        ClassShift,
        on_delete=models.PROTECT,
        related_name='classes',
        null=True,
        blank=True,
    )

    class_days = ArrayField(
        models.CharField(max_length=3, choices=WeekDay.choices),
        default=list,
    )
    start_time = models.TimeField()
    end_time = models.TimeField()

    # Soft delete (SRS RN-18)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['acronym_and_year']
        constraints = [
            models.CheckConstraint(
                check=models.Q(start_time__lt=models.F('end_time')),
                name='class_start_time_before_end_time',
            ),
        ]
        indexes = [
            models.Index(fields=['is_active'], name='class_is_active_idx'),
            models.Index(fields=['shift'], name='class_shift_idx'),
        ]

    def __str__(self):
        return f"{self.acronym_and_year} - {self.course_name}"
