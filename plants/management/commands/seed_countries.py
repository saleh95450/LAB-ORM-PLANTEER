from urllib.request import Request, urlopen

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

from plants.models import Country, Plant

# Representative native countries, not exhaustive ranges. See README sources.
# Broccoli records its cultivated origin; Phalaenopsis covers the genus.
NATIVE_COUNTRIES = {
    'Samar tree (السمر)': ['Saudi Arabia', 'Oman'],
    'Monstera deliciosa': ['Mexico', 'Guatemala'],
    'Golden pothos': ['French Polynesia'],
    'Aloe vera': ['Oman'],
    'Sweet basil': ['India', 'Thailand'],
    'Snake plant': ['Nigeria', 'Cameroon'],
    'Echeveria': ['Mexico'],
    'Rosemary': ['Spain', 'Italy', 'Morocco'],
    'Moth orchid': ['Philippines', 'Indonesia'],
    'Tomato': ['Peru'],
    'Carrot': ['Afghanistan', 'Iran', 'Turkey'],
    'Broccoli': ['Italy'],
    'Bell pepper': ['Mexico'],
}


class Command(BaseCommand):
    help = 'Add starter countries and download their flags from flag-icons (MIT).'

    def handle(self, *args, **options):
        # Fixed, trusted SVG assets; custom admin uploads use ImageField validation.
        countries = [('Saudi Arabia', 'sa'), ('Iraq', 'iq'), ('Kuwait', 'kw')]
        countries += [('Mexico', 'mx'), ('Guatemala', 'gt'), ('French Polynesia', 'pf'),
                      ('Oman', 'om'), ('India', 'in'), ('Thailand', 'th'),
                      ('Nigeria', 'ng'), ('Cameroon', 'cm'), ('Spain', 'es'),
                      ('Italy', 'it'), ('Morocco', 'ma'), ('Philippines', 'ph'),
                      ('Indonesia', 'id'), ('Peru', 'pe'), ('Afghanistan', 'af'),
                      ('Iran', 'ir'), ('Turkey', 'tr')]
        for name, code in countries:
            country, _ = Country.objects.get_or_create(name=name)
            if country.flag:
                continue
            url = f'https://cdn.jsdelivr.net/gh/lipis/flag-icons@7.3.2/flags/4x3/{code}.svg'
            try:
                request = Request(url, headers={'User-Agent': 'Planteer/1.0'})
                with urlopen(request, timeout=30) as response:
                    content = response.read()
                if b'<svg' not in content:
                    raise ValueError('Expected an SVG flag')
            except Exception as error:
                raise CommandError(f'Could not download {name} flag: {error}') from error
            country.flag.save(f'{code}.svg', ContentFile(content), save=True)
        for name, native_countries in NATIVE_COUNTRIES.items():
            for plant in Plant.objects.filter(name=name):
                if not plant.countries.exists():
                    plant.countries.add(*Country.objects.filter(name__in=native_countries))
        self.stdout.write(self.style.SUCCESS('Starter countries, flags, and plant origins are ready.'))
