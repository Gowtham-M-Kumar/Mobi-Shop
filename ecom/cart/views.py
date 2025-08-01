from django.shortcuts import render , get_object_or_404
from .cart import Cart
from store.models import Product
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse

def cart_summary(request):
    cart = Cart(request)
    return render(request, "cart_summary.html", {"cart": cart, "total": cart.get_total()})


def cart_add(request):
    cart = Cart(request)
    if request.POST.get('action') == 'post':
        product_id = int(request.POST.get('product_id'))
        quantity = int(request.POST.get('quantity', 1))
        product = get_object_or_404(Product, id=product_id)
        cart.add(product=product, quantity=quantity)
        # Redirect to cart summary page after adding item
        return HttpResponseRedirect(reverse('cart_summary'))
    # If not POST, redirect to home
    return HttpResponseRedirect(reverse('home'))


def cart_update(request):
    cart = Cart(request)
    if request.POST.get('action') == 'post':
        product_id = int(request.POST.get('product_id'))
        quantity = int(request.POST.get('quantity', 1))
        product = get_object_or_404(Product, id=product_id)
        cart.update(product=product, quantity=quantity)
        response = JsonResponse({'qty': cart.__len__(), 'total': cart.get_total()})
        return response
    return HttpResponseRedirect(reverse('cart_summary'))


def cart_delete(request):
    cart = Cart(request)
    if request.POST.get('action') == 'post':
        product_id = int(request.POST.get('product_id'))
        product = get_object_or_404(Product, id=product_id)
        cart.remove(product)
        response = JsonResponse({'qty': cart.__len__(), 'total': cart.get_total()})
        return response
    return HttpResponseRedirect(reverse('cart_summary'))

