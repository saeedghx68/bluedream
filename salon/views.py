import re
from itertools import groupby

from django.conf import settings
from django.core.paginator import Paginator
from django.utils.html import escape
from django.utils.translation import get_language
from django.views.generic import TemplateView

from .models import ClientReview, Contact, PriceItem, SiteImage, WorkingDay
from .services.google_reviews import GoogleReviewsError, fetch_google_reviews


COPY_BY_LANGUAGE = {
	'en': {
		'nav_services': 'Services',
		'nav_about': 'About',
		'nav_hours': 'Working Hours',
		'nav_reviews': 'Reviews',
		'nav_contact': 'Contact',
		'hero_kicker': 'Curly Hair Studio in Amsterdam',
		'hero_title': 'Blue dreams curly hair salon',
		'hero_subtitle': 'Healthy curls, modern color, and shape-focused cuts for every texture.',
		'hero_cta_prices': 'See Prices',
		'hero_cta_book': 'Book Online',
		'about_title': 'About Blue Dreams by Sahra',
		'about_p1': 'Welcome to Blue Dreams by Sahra.',
		'about_p2': 'Specialised in curly hair transformation, I focus on enhancing natural curls, reducing frizz, and creating healthy, defined results tailored to each client.',
		'about_p3': 'With over 17 years of experience in hairdressing and advanced focus on curly hair techniques, I understand the challenges of managing curls, waves, and textured hair.',
		'about_p4': 'Each appointment is personalised from consultation to final styling, ensuring your curls look their best, even days after your visit.',
		'about_p5': 'Whether you are struggling with dryness, frizz, or undefined curls, this is a space where your natural hair is truly understood.',
		'prices_title': 'Price List',
		'prices_subtitle': 'Simple and transparent pricing.',
		'prices_filter_label': 'Category',
		'prices_filter_all': 'All categories',
		'book_button': 'Book Online',
		'hours_title': 'Working Days',
		'hours_subtitle': 'Open times for each day.',
		'reviews_title': 'Client Reviews',
		'reviews_subtitle': 'What clients say about their experience.',
		'reviews_empty': 'No reviews are available from Google right now.',
		'reviews_pagination_prev': 'Previous',
		'reviews_pagination_next': 'Next',
		'reviews_page': 'Page',
		'reviews_of': 'of',
		'reviews_all_google': 'See all on Google Maps',
		'contact_title': 'Contact',
		'contact_subtitle': 'Send a message or call for questions.',
		'address': 'Address',
		'email': 'Email',
		'mobile': 'Mobile',
		'instagram': 'Instagram',
		'map': 'Google Maps',
		'copyright': 'All rights reserved.',
	},
	'nl': {
		'nav_services': 'Prijzen',
		'nav_about': 'Over',
		'nav_hours': 'Openingstijden',
		'nav_reviews': 'Reviews',
		'nav_contact': 'Contact',
		'hero_kicker': 'Krullenkapsalon in Amsterdam',
		'hero_title': 'Blue dreams curly hair salon',
		'hero_subtitle': 'Gezonde krullen, moderne kleur en shape-gerichte knipbeurten voor elke textuur.',
		'hero_cta_prices': 'Bekijk Prijzen',
		'hero_cta_book': 'Boek Online',
		'about_title': 'Over Blue Dreams by Sahra',
		'about_p1': 'Welkom bij Blue Dreams by Sahra.',
		'about_p2': 'Gespecialiseerd in krullen transformaties richt ik me op het versterken van natuurlijke krullen, het verminderen van pluis en het creeren van gezonde, gedefinieerde resultaten op maat voor elke klant.',
		'about_p3': 'Met meer dan 17 jaar ervaring in het kappersvak en een gevorderde focus op krultechnieken begrijp ik de uitdagingen van krullen, golven en getextureerd haar.',
		'about_p4': 'Elke afspraak is persoonlijk, van consultatie tot eindstyling, zodat je krullen er op hun best uitzien, zelfs dagen na je bezoek.',
		'about_p5': 'Of je nu worstelt met droogte, pluis of ongedefinieerde krullen, dit is een plek waar je natuurlijke haar echt wordt begrepen.',
		'prices_title': 'Prijslijst',
		'prices_subtitle': 'Eenvoudige en transparante prijzen.',
		'prices_filter_label': 'Categorie',
		'prices_filter_all': 'Alle categorieen',
		'book_button': 'Online Boeken',
		'hours_title': 'Werkdagen',
		'hours_subtitle': 'Openingstijden per dag.',
		'reviews_title': 'Klantreviews',
		'reviews_subtitle': 'Wat klanten zeggen over hun ervaring.',
		'reviews_empty': 'Er zijn nu geen reviews beschikbaar vanuit Google.',
		'reviews_pagination_prev': 'Vorige',
		'reviews_pagination_next': 'Volgende',
		'reviews_page': 'Pagina',
		'reviews_of': 'van',
		'reviews_all_google': 'Bekijk alles op Google Maps',
		'contact_title': 'Contact',
		'contact_subtitle': 'Stuur een bericht of bel voor vragen.',
		'address': 'Adres',
		'email': 'E-mail',
		'mobile': 'Mobiel',
		'instagram': 'Instagram',
		'map': 'Google Maps',
		'copyright': 'Alle rechten voorbehouden.',
	},
}


class HomePageView(TemplateView):
	template_name = 'salon/home.html'

	@staticmethod
	def _build_about_html(text):
		if not text:
			return ''

		# Preserve rich HTML authored in admin; fallback to paragraphized plain text.
		if re.search(r'<[a-zA-Z][^>]*>', text):
			return text

		paragraphs = [
			escape(paragraph.strip())
			for paragraph in re.split(r'\n\s*\n+', text)
			if paragraph.strip()
		]
		return ''.join(f'<p>{paragraph}</p>' for paragraph in paragraphs)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)

		language = (get_language() or 'en').split('-')[0]
		copy = COPY_BY_LANGUAGE.get(language, COPY_BY_LANGUAGE['en'])

		query_string = self.request.META.get('QUERY_STRING', '')
		current_path = self.request.path
		if current_path.startswith('/nl/'):
			base_path = current_path[3:]
			if not base_path:
				base_path = '/'
		else:
			base_path = current_path

		if not base_path.startswith('/'):
			base_path = f'/{base_path}'

		lang_en_url = base_path
		lang_nl_url = f'/nl{base_path}' if base_path != '/' else '/nl/'
		if query_string:
			lang_en_url = f'{lang_en_url}?{query_string}'
			lang_nl_url = f'{lang_nl_url}?{query_string}'

		contact = Contact.objects.first()
		hero_images = SiteImage.objects.filter(section=SiteImage.Section.HERO, is_active=True)
		about_images = SiteImage.objects.filter(section=SiteImage.Section.ABOUT, is_active=True)

		default_about_text_by_language = {
			'en': '\n\n'.join([copy['about_p2'], copy['about_p3'], copy['about_p4'], copy['about_p5']]),
			'nl': '\n\n'.join([
				COPY_BY_LANGUAGE['nl']['about_p2'],
				COPY_BY_LANGUAGE['nl']['about_p3'],
				COPY_BY_LANGUAGE['nl']['about_p4'],
				COPY_BY_LANGUAGE['nl']['about_p5'],
			]),
		}

		about_text_by_language = {
			'en': contact.about_text_en if contact else '',
			'nl': contact.about_text_nl if contact else '',
		}
		about_text = about_text_by_language.get(language) or default_about_text_by_language.get(language)
		if not about_text:
			about_text = default_about_text_by_language['en']

		about_rich_text = self._build_about_html(about_text)

		price_items = PriceItem.objects.filter(is_active=True)
		valid_categories = {choice[0] for choice in PriceItem.Category.choices}
		default_price_category = PriceItem.Category.LADIES_CURLY_TRANSFORMATION
		raw_selected_price_category = self.request.GET.get('category', default_price_category).strip()

		if raw_selected_price_category == 'all':
			selected_price_category = ''
		elif raw_selected_price_category in valid_categories:
			selected_price_category = raw_selected_price_category
		else:
			selected_price_category = default_price_category

		filtered_price_items = price_items
		if selected_price_category:
			filtered_price_items = price_items.filter(category=selected_price_category)

		price_category_options = [
			{
				'value': code,
				'label': label,
			}
			for code, label in PriceItem.Category.choices
		]

		price_groups = []
		for category, items_iter in groupby(filtered_price_items, key=lambda item: item.category):
			items = list(items_iter)
			if not items:
				continue
			price_groups.append(
				{
					'category': category,
					'label': items[0].get_category_display(),
					'items': items,
				}
			)

		google_reviews = []
		reviews_error = ''
		place_url = ''

		# Always keep local admin reviews as a no-key fallback.
		manual_reviews = [
			{
				'author_name': review.author_name,
				'rating': review.rating,
				'text': review.text,
				'relative_time_description': review.relative_time_description,
			}
			for review in ClientReview.objects.filter(is_active=True)
		]

		if settings.GOOGLE_PLACES_API_KEY:
			try:
				reviews_payload = fetch_google_reviews(max_reviews=20)
				google_reviews = reviews_payload.get('reviews', [])
				place_url = reviews_payload.get('place_url', '')
			except GoogleReviewsError as exc:
				reviews_error = str(exc)

		if not google_reviews:
			google_reviews = manual_reviews
			if manual_reviews:
				reviews_error = ''

		reviews_page_number = self.request.GET.get('reviews_page', 1)
		reviews_paginator = Paginator(google_reviews, 3)
		reviews_page_obj = reviews_paginator.get_page(reviews_page_number)

		next_reviews_url = ''
		prev_reviews_url = ''
		if reviews_page_obj.has_next():
			query = self.request.GET.copy()
			query['reviews_page'] = reviews_page_obj.next_page_number()
			next_reviews_url = f'?{query.urlencode()}#reviews'
		if reviews_page_obj.has_previous():
			query = self.request.GET.copy()
			query['reviews_page'] = reviews_page_obj.previous_page_number()
			prev_reviews_url = f'?{query.urlencode()}#reviews'

		context.update(
			{
				'copy': copy,
				'language_code': language,
				'lang_en_url': lang_en_url,
				'lang_nl_url': lang_nl_url,
				'contact': contact,
				'working_days': WorkingDay.objects.all(),
				'price_groups': price_groups,
				'price_category_options': price_category_options,
				'selected_price_category': selected_price_category,
				'google_reviews_page': reviews_page_obj,
				'reviews_error': reviews_error,
				'next_reviews_url': next_reviews_url,
				'prev_reviews_url': prev_reviews_url,
				'hero_images': hero_images,
				'hero_image': hero_images.first(),
				'about_image': about_images.first(),
				'about_rich_text': about_rich_text,
				'book_url': contact.treatwell_booking_url if contact else '',
				'google_maps_url': place_url or (contact.google_maps_url if contact else ''),
			}
		)
		return context
