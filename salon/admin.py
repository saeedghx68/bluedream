from django import forms
from django.contrib import admin
from django.utils.html import format_html
from ckeditor.widgets import CKEditorWidget

from .models import ClientReview, Contact, PriceItem, SiteImage, WorkingDay


class ContactAdminForm(forms.ModelForm):
	class Meta:
		model = Contact
		fields = '__all__'
		widgets = {
			'about_text_en': CKEditorWidget(config_name='about_editor'),
			'about_text_nl': CKEditorWidget(config_name='about_editor'),
		}


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
	form = ContactAdminForm
	list_display = ('address', 'email', 'mobile_phone', 'price_list_note', 'instagram_profile')
	fields = (
		'address',
		'email',
		'mobile_phone',
		'instagram_url',
		'google_maps_url',
		'treatwell_booking_url',
		'price_list_note',
		'about_text_en',
		'about_text_nl',
	)

	def instagram_profile(self, obj):
		if not obj.instagram_url:
			return '-'
		return format_html('<a href="{}" target="_blank" rel="noreferrer">Instagram</a>', obj.instagram_url)

	instagram_profile.short_description = 'Instagram'


@admin.register(WorkingDay)
class WorkingDayAdmin(admin.ModelAdmin):
	list_display = ('localized_day_name', 'localized_status', 'is_closed')
	readonly_fields = ('display_order',)
	ordering = ('display_order',)


@admin.register(PriceItem)
class PriceItemAdmin(admin.ModelAdmin):
	list_display = ('category', 'title', 'description', 'price_type', 'formatted_price', 'is_active', 'display_order')
	list_filter = ('category', 'price_type', 'is_active')
	ordering = ('category', 'display_order')
	search_fields = ('title', 'description')


@admin.register(SiteImage)
class SiteImageAdmin(admin.ModelAdmin):
	list_display = ('title', 'section', 'thumbnail', 'is_active', 'display_order')
	list_filter = ('section', 'is_active')
	ordering = ('section', 'display_order')

	def thumbnail(self, obj):
		if not obj.image:
			return '-'
		return format_html('<img src="{}" style="height:56px;border-radius:10px;"/>', obj.image.url)

	thumbnail.short_description = 'Preview'


@admin.register(ClientReview)
class ClientReviewAdmin(admin.ModelAdmin):
	list_display = ('author_name', 'rating', 'relative_time_description', 'is_active', 'display_order')
	list_filter = ('rating', 'is_active')
	search_fields = ('author_name', 'text')
	ordering = ('display_order', 'id')
