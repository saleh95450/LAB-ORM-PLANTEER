from django.test import TestCase
from django.urls import reverse
from .models import Plant, Comment, Country
from main.models import Contact

class PlantFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.plant = Plant.objects.create(name='Sweet basil', about='A fragrant herb', used_for='Pesto', category='herb', is_edible=True)
        cls.related = Plant.objects.create(name='Rosemary', about='An aromatic herb', used_for='Cooking', category='herb', is_edible=True)
        Plant.objects.create(name='Monstera', about='Split leaves', used_for='Decor', category='indoor')

    def test_pages_render(self):
        for url in ['/', '/plants/all/', '/plants/search/', '/plants/new/', '/contact/', '/contact/messages/', self.plant.get_absolute_url(), reverse('plant_update', args=[self.plant.pk]), reverse('plant_delete', args=[self.plant.pk])]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_search_and_combined_filters(self):
        response = self.client.get('/plants/search/', {'q': 'basil', 'category': 'herb', 'is_edible': 'true'})
        self.assertQuerySetEqual(response.context['plants'], [self.plant])
        response = self.client.get('/plants/all/', {'is_edible': 'false'})
        self.assertEqual(response.context['plants'].count(), 1)

    def test_detail_related_and_comments(self):
        response = self.client.get(self.plant.get_absolute_url())
        self.assertQuerySetEqual(response.context['related'], [self.related])
        self.client.post(self.plant.get_absolute_url(), {'full_name': 'A gardener', 'content': 'Pinch the tips!'})
        self.assertEqual(Comment.objects.get().plant, self.plant)
        self.assertEqual(self.client.post(self.plant.get_absolute_url(), {'full_name': '', 'content': ''}).status_code, 200)
        self.assertEqual(Comment.objects.count(), 1)

    def test_create_update_and_post_only_delete(self):
        data = {'name': 'Mint', 'about': 'Fresh herb', 'used_for': 'Tea', 'category': 'herb', 'is_edible': 'on', 'light': 'Sun', 'water': 'Regularly'}
        response = self.client.post('/plants/new/', data)
        mint = Plant.objects.get(name='Mint')
        self.assertRedirects(response, mint.get_absolute_url())
        data['name'] = 'Garden mint'
        self.client.post(reverse('plant_update', args=[mint.pk]), data)
        mint.refresh_from_db()
        self.assertEqual(mint.name, 'Garden mint')
        url = reverse('plant_delete', args=[mint.pk])
        self.client.get(url)
        self.assertTrue(Plant.objects.filter(pk=mint.pk).exists())
        self.client.post(url)
        self.assertFalse(Plant.objects.filter(pk=mint.pk).exists())

    def test_contact_validation_and_email_privacy(self):
        data = {'first_name': 'Sara', 'last_name': 'Green', 'email': 'sara@example.com', 'message': 'Hello gardeners'}
        self.assertRedirects(self.client.post('/contact/', data), '/contact/')
        self.assertEqual(Contact.objects.count(), 1)
        response = self.client.get('/contact/messages/')
        self.assertContains(response, 'Hello gardeners')
        self.assertNotContains(response, 'sara@example.com')
        data['email'] = 'invalid'
        self.assertEqual(self.client.post('/contact/', data).status_code, 200)
        self.assertEqual(Contact.objects.count(), 1)

    def test_csrf_is_enforced(self):
        from django.test import Client
        self.assertEqual(Client(enforce_csrf_checks=True).post('/plants/new/', {}).status_code, 403)

    def test_missing_plant(self):
        self.assertEqual(self.client.get('/plants/99999/detail/').status_code, 404)

    def test_native_country_filter_and_combined_filters(self):
        saudi = Country.objects.create(name='Saudi Arabia', flag='countries/sa.svg')
        iraq = Country.objects.create(name='Iraq', flag='countries/iq.svg')
        self.plant.countries.add(saudi, iraq)
        self.related.countries.add(iraq)
        response = self.client.get(reverse('plant_list'), {'country': saudi.pk, 'q': 'basil', 'category': 'herb', 'is_edible': 'true'})
        self.assertQuerySetEqual(response.context['plants'], [self.plant])
        self.assertContains(response, f'value="{saudi.pk}" selected')
        self.assertContains(response, '/media/countries/sa.svg')
        self.assertContains(response, f'href="{saudi.get_absolute_url()}"')
        response = self.client.get(reverse('plant_list'), {'country': iraq.pk})
        self.assertEqual(response.context['plants'].count(), 2)
        for value in ['invalid', '99999999999999999999999999999999', '-1', '999999']:
            response = self.client.get(reverse('plant_list'), {'country': value})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context['plants'].count(), 0)

    def test_country_page_and_detail_links(self):
        country = Country.objects.create(name='Saudi Arabia', flag='countries/sa.svg')
        response = self.client.get(country.get_absolute_url())
        self.assertContains(response, 'No plants added for this country yet.')
        self.plant.countries.add(country)
        response = self.client.get(self.plant.get_absolute_url())
        self.assertContains(response, f'href="{country.get_absolute_url()}"')
        self.assertContains(response, '/media/countries/sa.svg')
        response = self.client.get(country.get_absolute_url())
        self.assertQuerySetEqual(response.context['plants'], [self.plant])
        self.assertTemplateUsed(response, 'partials/card.html')
        self.assertContains(response, 'card-countries')
        self.assertContains(response, '/media/countries/sa.svg')
        self.assertEqual(self.client.get(reverse('country_plants', args=[99999])).status_code, 404)

    def test_plant_form_saves_and_updates_multiple_countries(self):
        saudi = Country.objects.create(name='Saudi Arabia', flag='countries/sa.svg')
        iraq = Country.objects.create(name='Iraq', flag='countries/iq.svg')
        data = {'name': 'Test plant', 'about': 'Description', 'used_for': 'Garden', 'category': 'herb', 'light': 'Sun', 'water': 'Regularly', 'countries': [saudi.pk, iraq.pk]}
        response = self.client.post(reverse('plant_new'), data)
        plant = Plant.objects.get(name='Test plant')
        self.assertRedirects(response, plant.get_absolute_url())
        self.assertCountEqual(plant.countries.all(), [saudi, iraq])
        data['countries'] = [iraq.pk]
        self.client.post(reverse('plant_update', args=[plant.pk]), data)
        self.assertQuerySetEqual(plant.countries.all(), [iraq])
        data['countries'] = []
        self.client.post(reverse('plant_update', args=[plant.pk]), data)
        self.assertFalse(plant.countries.exists())
        self.assertEqual(Country.objects.count(), 2)
