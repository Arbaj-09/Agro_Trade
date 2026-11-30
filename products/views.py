from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Product, Category
from .forms import CategoryForm, ProductForm
from ml.services.recommendations import RecommendationService


def _canonical_category(value):
    value = (value or '').strip()
    aliases = {
        'vegetable': 'Vegetables', 'vegetables': 'Vegetables',
        'grain': 'Grains', 'grains': 'Grains',
        'fruit': 'Fruits', 'fruits': 'Fruits',
    }
    return aliases.get(value.casefold(), value.title())

def products(request):
    all_products = Product.objects.filter(is_active=True).select_related('farmer', 'category_fk')
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        all_products = all_products.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query)
        )
    
    # Build categories from both the newer Category relation and older text values.
    category_values = set(Category.objects.values_list('name', flat=True))
    category_values.update(
        value for value in Product.objects.exclude(category__isnull=True)
        .exclude(category='').values_list('category', flat=True)
    )
    categories = [
        {'value': label, 'label': label}
        for label in sorted({_canonical_category(value) for value in category_values}, key=str.casefold)
    ]

    # Filter by either the related category or the legacy text category.
    category_filter = request.GET.get('category', '')
    if category_filter:
        if category_filter.isdigit():
            # Keep old category links working.
            all_products = all_products.filter(category_fk_id=category_filter)
            category_filter = _canonical_category(Category.objects.filter(id=category_filter).values_list('name', flat=True).first())
        else:
            category_filter = _canonical_category(category_filter)
            matching_legacy_names = [
                value for value in category_values
                if _canonical_category(value) == category_filter
            ]
            all_products = all_products.filter(
                Q(category_fk__name__iexact=category_filter) |
                Q(category__in=matching_legacy_names)
            )
    
    # Filter by price range
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    if min_price:
        all_products = all_products.filter(price__gte=min_price)
    if max_price:
        all_products = all_products.filter(price__lte=max_price)
    
    # Sort
    sort_by = request.GET.get('sort', '')
    if sort_by == 'price_low':
        all_products = all_products.order_by('price')
    elif sort_by == 'price_high':
        all_products = all_products.order_by('-price')
    elif sort_by == 'newest':
        all_products = all_products.order_by('-created_at')
    elif sort_by == 'name':
        all_products = all_products.order_by('name')
    
    return render(request, 'products.html', {
        'products': all_products,
        'categories': categories,
        'search_query': search_query,
        'category_filter': category_filter,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by,
    })

def product_details(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)

    # Get recommendations using ML service
    recommendation_service = RecommendationService()
    recommendations = recommendation_service.get_recommendations(product_id, top_n=4)

    return render(request, 'product_details.html', {
        'product': product,
        'recommendations': recommendations
    })

# Category Management Views
@login_required
def category_list(request):
    categories = Category.objects.all()
    return render(request, 'products/category_list.html', {
        'categories': categories
    })

@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully')
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'products/category_form.html', {
        'form': form,
        'action': 'Create'
    })

@login_required
def category_detail(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    products = category.products.filter(is_active=True)
    return render(request, 'products/category_detail.html', {
        'category': category,
        'products': products
    })

@login_required
def category_update(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully')
            return redirect('category_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'products/category_form.html', {
        'form': form,
        'category': category,
        'action': 'Update'
    })

@login_required
def category_delete(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        # Check if category has products
        if category.products.exists():
            messages.error(request, 'Cannot delete category with existing products')
            return redirect('category_detail', category_id=category_id)
        category.delete()
        messages.success(request, 'Category deleted successfully')
        return redirect('category_list')
    return render(request, 'products/category_delete.html', {
        'category': category
    })
