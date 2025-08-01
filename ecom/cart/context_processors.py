from .cart import Cart


#create context processor so our cart workon all pages of site

def cart(request):
    #return the defayult data from cart
    return {'cart': Cart(request)}