import os
import django
import random
import requests
from django.core.files.base import ContentFile
from django.utils.text import slugify

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nessfood.settings')
django.setup()

from apps.products.models import Category, Product, ProductImage, Tag

def seed():
    print("Starting seeding process...")

    # 1. Create Tags
    tags_data = [
        {'name': 'Nouveau', 'color': '#2ecc71'},
        {'name': 'Populaire', 'color': '#e67e22'},
        {'name': 'Promotion', 'color': '#e74c3c'},
        {'name': 'Végétarien', 'color': '#27ae60'},
        {'name': 'Épicé', 'color': '#c0392b'},
    ]
    
    tags = {}
    for t_data in tags_data:
        tag, _ = Tag.objects.get_or_create(name=t_data['name'], defaults={'color': t_data['color']})
        tags[t_data['name']] = tag

    # 2. Create Categories
    categories_data = [
        {
            'name': 'Plakalidrom',
            'desc': 'Notre spécialité phare : le Plakali prêt à consommer.',
            'img': 'https://images.unsplash.com/photo-1547592180-85f173990554?q=80&w=800'
        },
        {
            'name': 'Sauces Authentiques',
            'desc': 'Sauces Gombo, Grain, Kpala et plus encore.',
            'img': 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?q=80&w=800'
        },
        {
            'name': 'Accompagnements',
            'desc': 'Attiéké, Banane plantain, riz et autres.',
            'img': 'https://images.unsplash.com/photo-1604329760661-e71dc83f8f26?q=80&w=800'
        },
        {
            'name': 'Boissons Locales',
            'desc': 'Bissap, Gnamakou (Gingembre), et jus de baobab.',
            'img': 'https://images.unsplash.com/photo-1556881712-65f57000ced6?q=80&w=800'
        },
        {
            'name': 'Épices & Condiments',
            'desc': 'Piment sec, cube Maggi, et mélanges secrets.',
            'img': 'https://images.unsplash.com/photo-1506368249639-73a05d6f6488?q=80&w=800'
        }
    ]

    cats = {}
    for c_data in categories_data:
        cat, created = Category.objects.get_or_create(
            name=c_data['name'], 
            defaults={'description': c_data['desc']}
        )
        cats[c_data['name']] = cat
        # For simple seeding, we just use the URL in the frontend or download if needed
        # But here we'll just keep it simple.

    # 3. Create Products
    products_to_create = [
        # Plakalidrom
        {
            'name': 'Plakalidrom Format Familial',
            'cat': 'Plakalidrom',
            'price': 45.00,
            'orig': 55.00,
            'desc': 'Idéal pour 4-5 personnes. Préparation traditionnelle.',
            'tags': ['Populaire', 'Promotion'],
            'img': 'https://images.unsplash.com/photo-1547592180-85f173990554?q=80&w=1200'
        },
        {
            'name': 'Plakalidrom Solo',
            'cat': 'Plakalidrom',
            'price': 12.50,
            'orig': None,
            'desc': 'Portion individuelle de 500g.',
            'tags': ['Nouveau'],
            'img': 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?q=80&w=1200'
        },
        {
            'name': 'Plakalidrom Premium Gold',
            'cat': 'Plakalidrom',
            'price': 65.00,
            'orig': 85.00,
            'desc': 'Edition limitée avec poissons fins et crustacés.',
            'tags': ['Populaire'],
            'img': 'https://images.unsplash.com/photo-1604329760661-e71dc83f8f26?q=80&w=1200'
        },
        
        # Sauces
        {
            'name': 'Sauce Gombo Royale',
            'cat': 'Sauces Authentiques',
            'price': 18.00,
            'orig': None,
            'desc': 'Gombo frais, viande de boeuf et poisson fumé.',
            'tags': ['Populaire'],
            'img': 'https://images.unsplash.com/photo-1547592166-23ac45744acd?q=80&w=1200'
        },
        {
            'name': 'Sauce Grain (Palme)',
            'cat': 'Sauces Authentiques',
            'price': 16.50,
            'orig': 20.00,
            'desc': 'Onctueuse et riche en saveurs de Côte d\'Ivoire.',
            'tags': ['Promotion'],
            'img': 'https://images.unsplash.com/photo-1455619411447-aa728276f59d?q=80&w=1200'
        },
        {
            'name': 'Sauce Kpala (Feuilles)',
            'cat': 'Sauces Authentiques',
            'price': 15.00,
            'orig': None,
            'desc': 'Base de feuilles de jute, très nutritive.',
            'tags': ['Végétarien'],
            'img': 'https://images.unsplash.com/photo-1543339308-43e59d6b73a6?q=80&w=1200'
        },
        
        # Accompagnements
        {
            'name': 'Attiéké Frais (Semoule de manioc)',
            'cat': 'Accompagnements',
            'price': 5.50,
            'orig': 7.00,
            'desc': 'Le compagnon indispensable de vos poissons grillés.',
            'tags': ['Populaire', 'Végétarien'],
            'img': 'https://images.unsplash.com/photo-1621510456681-2200508933e8?q=80&w=1200'
        },
        {
            'name': 'Alloco (Bananes frites)',
            'cat': 'Accompagnements',
            'price': 8.00,
            'orig': None,
            'desc': 'Bananes plantains mûres frites à la perfection.',
            'tags': ['Populaire', 'Végétarien'],
            'img': 'https://images.unsplash.com/photo-1604329760661-e71dc83f8f26?q=80&w=1200'
        },
        
        # Boissons
        {
            'name': 'Bissap Rouge (Hibiscus)',
            'cat': 'Boissons Locales',
            'price': 4.50,
            'orig': None,
            'desc': 'Jus de fleurs d\'hibiscus séchées, menthe et sucre.',
            'tags': ['Nouveau', 'Végétarien'],
            'img': 'https://images.unsplash.com/photo-1556881712-65f57000ced6?q=80&w=1200'
        },
        {
            'name': 'Gnamakou (Jus de Gingembre)',
            'cat': 'Boissons Locales',
            'price': 4.50,
            'orig': None,
            'desc': 'Puissant et rafraîchissant. Naturellement tonique.',
            'tags': ['Épicé', 'Végétarien'],
            'img': 'https://images.unsplash.com/photo-1615478503562-ec2e89249ef2?q=80&w=1200'
        },
        {
            'name': 'Jus de Baobab (Bouye)',
            'cat': 'Boissons Locales',
            'price': 6.00,
            'orig': 8.00,
            'desc': 'Riche en vitamine C et calcium.',
            'tags': ['Promotion', 'Végétarien'],
            'img': 'https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?q=80&w=1200'
        },

        # Epices
        {
            'name': 'Piment en Poudre Ultra Fort',
            'cat': 'Épices & Condiments',
            'price': 3.50,
            'orig': None,
            'desc': 'Récolté à Abidjan. Attention : très piquant !',
            'tags': ['Épicé', 'Végétarien'],
            'img': 'https://images.unsplash.com/photo-1506368249639-73a05d6f6488?q=80&w=1200'
        },
        {
            'name': 'Mélange Secret Ness Food',
            'cat': 'Épices & Condiments',
            'price': 9.99,
            'orig': 12.99,
            'desc': 'Le secret de nos meilleures sauces gombo.',
            'tags': ['Populaire', 'Nouveau'],
            'img': 'https://images.unsplash.com/photo-1532336414038-cf19250c5757?q=80&w=1200'
        },
    ]

    for p_data in products_to_create:
        prod, created = Product.objects.get_or_create(
            name=p_data['name'],
            defaults={
                'category': cats[p_data['cat']],
                'price': p_data['price'],
                'original_price': p_data['orig'],
                'description': p_data['desc'],
                'short_description': p_data['desc'][:100],
                'stock': random.randint(10, 100),
                'is_featured': 'Populaire' in p_data['tags'],
                'is_hero_slider': random.choice([True, False, False]),
            }
        )
        
        # Add tags
        for t_name in p_data['tags']:
            prod.tags.add(tags[t_name])
            
        # Add primary image
        # Note: In a real environment, we'd download the image. 
        # Here we'll just check if it already has images.
        if prod.images.count() == 0:
            # We can't easily download and save ImageField in this environment without requests + permissions
            # but we can try a simple request to get it.
            try:
                response = requests.get(p_data['img'], timeout=5)
                if response.status_code == 200:
                    img_name = f"{prod.slug}.jpg"
                    prod_img = ProductImage(product=prod, is_primary=True, alt_text=prod.name)
                    prod_img.image.save(img_name, ContentFile(response.content), save=True)
            except Exception as e:
                print(f"Failed to download image for {prod.name}: {e}")

    print("Seeding completed successfully!")

if __name__ == "__main__":
    seed()
