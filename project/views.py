from django.http import JsonResponse, HttpResponse
from django.urls import get_resolver
from django.views.decorators.csrf import csrf_exempt
import re
from django.shortcuts import render
def api_front_page(request):
    return render(request, 'front_page.html')
   

@csrf_exempt
def api_discovery_view(request):
    # Get all URL patterns
    url_resolver = get_resolver()
    patterns = extract_url_patterns(url_resolver)
    
    return JsonResponse({'endpoints': patterns})

def extract_url_patterns(url_resolver, base=''):
    patterns = []
    for pattern in url_resolver.url_patterns:
        if hasattr(pattern, 'url_patterns'):
            # This is an included URLconf
            patterns.extend(extract_url_patterns(pattern, base + str(pattern.pattern)))
        else:
            # This is a regular pattern
            path = base + str(pattern.pattern)
                
            # Determine HTTP methods
            methods = ['GET']
            if hasattr(pattern.callback, 'view_class'):
                # For class-based views
                view_class = pattern.callback.view_class
                if hasattr(view_class, 'http_method_names'):
                    methods = [m.upper() for m in view_class.http_method_names if m.upper() != 'OPTIONS']
            
            patterns.append({
                'path': path,
                'name': pattern.name or '',
                'methods': methods
            })
    
    return patterns