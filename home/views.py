from django.shortcuts import render

# returns homepage html. no context is required.
def home(request):
	return render(request, template_name='home\\home.html', context={} )
