from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from django.core.exceptions import ValidationError
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _


class Contact(models.Model):
	address = models.CharField(max_length=255)
	email = models.EmailField()
	mobile_phone = models.CharField(max_length=32)
	instagram_url = models.URLField(blank=True)
	google_maps_url = models.URLField()
	treatwell_booking_url = models.URLField()
	price_list_note = models.CharField(max_length=255, blank=True)
	about_text_en = models.TextField(
		default=(
			'Specialised in curly hair transformation, I focus on enhancing natural curls, reducing frizz, and creating healthy, defined results tailored to each client.\n\n'
			'With over 17 years of experience in hairdressing and advanced focus on curly hair techniques, I understand the challenges of managing curls, waves, and textured hair.\n\n'
			'Each appointment is personalised from consultation to final styling, ensuring your curls look their best, even days after your visit.\n\n'
			'Whether you are struggling with dryness, frizz, or undefined curls, this is a space where your natural hair is truly understood.'
		)
	)
	about_text_nl = models.TextField(
		default=(
			'Gespecialiseerd in krullen transformaties richt ik me op het versterken van natuurlijke krullen, het verminderen van pluis en het creeren van gezonde, gedefinieerde resultaten op maat voor elke klant.\n\n'
			'Met meer dan 17 jaar ervaring in het kappersvak en een gevorderde focus op krultechnieken begrijp ik de uitdagingen van krullen, golven en getextureerd haar.\n\n'
			'Elke afspraak is persoonlijk, van consultatie tot eindstyling, zodat je krullen er op hun best uitzien, zelfs dagen na je bezoek.\n\n'
			'Of je nu worstelt met droogte, pluis of ongedefinieerde krullen, dit is een plek waar je natuurlijke haar echt wordt begrepen.'
		)
	)

	class Meta:
		verbose_name = 'Contact'
		verbose_name_plural = 'Contact'

	def __str__(self):
		return 'Blue dreams curly hair salon'


class WorkingDay(models.Model):
	class Day(models.TextChoices):
		MONDAY = 'MON', 'Monday'
		TUESDAY = 'TUE', 'Tuesday'
		WEDNESDAY = 'WED', 'Wednesday'
		THURSDAY = 'THU', 'Thursday'
		FRIDAY = 'FRI', 'Friday'
		SATURDAY = 'SAT', 'Saturday'
		SUNDAY = 'SUN', 'Sunday'

	DAY_ORDER = {
		Day.MONDAY: 1,
		Day.TUESDAY: 2,
		Day.WEDNESDAY: 3,
		Day.THURSDAY: 4,
		Day.FRIDAY: 5,
		Day.SATURDAY: 6,
		Day.SUNDAY: 7,
	}

	DAY_NAME_MAP = {
		'en': {
			Day.MONDAY: 'Monday',
			Day.TUESDAY: 'Tuesday',
			Day.WEDNESDAY: 'Wednesday',
			Day.THURSDAY: 'Thursday',
			Day.FRIDAY: 'Friday',
			Day.SATURDAY: 'Saturday',
			Day.SUNDAY: 'Sunday',
		},
		'nl': {
			Day.MONDAY: 'Maandag',
			Day.TUESDAY: 'Dinsdag',
			Day.WEDNESDAY: 'Woensdag',
			Day.THURSDAY: 'Donderdag',
			Day.FRIDAY: 'Vrijdag',
			Day.SATURDAY: 'Zaterdag',
			Day.SUNDAY: 'Zondag',
		},
	}

	CLOSED_LABELS = {
		'en': 'Closed',
		'nl': 'Gesloten',
	}

	day = models.CharField(max_length=3, choices=Day.choices, unique=True)
	open_time = models.TimeField(blank=True, null=True)
	close_time = models.TimeField(blank=True, null=True)
	is_closed = models.BooleanField(default=False)
	display_order = models.PositiveSmallIntegerField(default=0, editable=False)

	class Meta:
		ordering = ('display_order',)

	def clean(self):
		if self.is_closed:
			self.open_time = None
			self.close_time = None
			return

		if not self.open_time or not self.close_time:
			raise ValidationError(_('Both open and close times are required when the day is open.'))

		if self.open_time >= self.close_time:
			raise ValidationError(_('Open time must be earlier than close time.'))

	def save(self, *args, **kwargs):
		self.display_order = self.DAY_ORDER[self.day]
		self.full_clean()
		super().save(*args, **kwargs)

	@property
	def localized_day_name(self):
		language = (get_language() or 'en').split('-')[0]
		names = self.DAY_NAME_MAP.get(language, self.DAY_NAME_MAP['en'])
		return names.get(self.day, self.get_day_display())

	@property
	def localized_status(self):
		language = (get_language() or 'en').split('-')[0]
		if self.is_closed:
			return self.CLOSED_LABELS.get(language, self.CLOSED_LABELS['en'])
		if self.open_time and self.close_time:
			return f'{self.open_time.strftime("%H:%M")} - {self.close_time.strftime("%H:%M")}'
		return '-'

	def __str__(self):
		return f'{self.day} | {self.localized_status}'


class PriceItem(models.Model):
	class Category(models.TextChoices):
		LADIES_CURLY_TRANSFORMATION = '01', 'Ladies - Curly Hair Transformation Cut+style'
		MEN_HAIRCUTS = '02', 'Men - Haircuts'
		LADIES_HAIR_COLOURING_PERM = '03', 'Ladies - Hair Colouring & perm'
		LADIES_HIGHLIGHTS_BALAYAGE = '04', 'Ladies - Highlights & Balayage'
		LADIES_HAIR_TREATMENTS = '05', 'Ladies - Hair Treatments'
		LADIES_HAIRDRESSING = '06', 'Ladies -Hairdressing'

	class PriceType(models.TextChoices):
		FIXED = 'FIXED', 'Fixed price'
		STARTING = 'START', 'Starting from'

	PRICE_TYPE_LABELS = {
		'en': {
			PriceType.FIXED: 'Fixed price',
			PriceType.STARTING: 'Starting from',
		},
		'nl': {
			PriceType.FIXED: 'Vaste prijs',
			PriceType.STARTING: 'Vanaf prijs',
		},
	}

	category = models.CharField(max_length=2, choices=Category.choices, default=Category.LADIES_CURLY_TRANSFORMATION)
	title = models.CharField(max_length=120)
	description = models.CharField(max_length=255, blank=True)
	price_type = models.CharField(max_length=5, choices=PriceType.choices, default=PriceType.FIXED)
	price = models.DecimalField(max_digits=8, decimal_places=2)
	currency = models.CharField(max_length=4, default='EUR')
	display_order = models.PositiveSmallIntegerField(default=0)
	is_active = models.BooleanField(default=True)

	class Meta:
		ordering = ('category', 'display_order', 'id')

	@property
	def formatted_price(self):
		return f'{self.currency} {self.price:.2f}'

	@property
	def localized_price_type(self):
		language = (get_language() or 'en').split('-')[0]
		labels = self.PRICE_TYPE_LABELS.get(language, self.PRICE_TYPE_LABELS['en'])
		return labels.get(self.price_type, self.get_price_type_display())

	def __str__(self):
		if self.description:
			return f'{self.get_category_display()} | {self.title} ({self.description}) - {self.localized_price_type} {self.formatted_price}'
		return f'{self.get_category_display()} | {self.title} - {self.localized_price_type} {self.formatted_price}'


class SiteImage(models.Model):
	class Section(models.TextChoices):
		HERO = 'hero', 'Hero'
		ABOUT = 'about', 'About'
		GALLERY = 'gallery', 'Gallery'

	title = models.CharField(max_length=120)
	section = models.CharField(max_length=20, choices=Section.choices)
	image = models.ImageField(upload_to='site_images/')
	caption = models.CharField(max_length=255, blank=True)
	display_order = models.PositiveSmallIntegerField(default=0)
	is_active = models.BooleanField(default=True)

	class Meta:
		ordering = ('section', 'display_order', 'id')

	def __str__(self):
		return f'{self.title} ({self.section})'


class ClientReview(models.Model):
	author_name = models.CharField(max_length=120)
	rating = models.PositiveSmallIntegerField(default=5, validators=[MinValueValidator(1), MaxValueValidator(5)])
	text = models.TextField()
	relative_time_description = models.CharField(max_length=64, blank=True)
	display_order = models.PositiveSmallIntegerField(default=0)
	is_active = models.BooleanField(default=True)

	class Meta:
		ordering = ('display_order', 'id')

	def __str__(self):
		return f'{self.author_name} | {self.rating}/5'

