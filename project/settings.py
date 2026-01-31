
import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv 

load_dotenv()
# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
#commit test


DEBUG = False

# SECURITY WARNING: keep the secret key used in production secret!
# Using config() function (assuming you have django-environ or similar)
SECRET_KEY = os.environ.get('SECRET_KEY', default='django-insecure-default-key-for-dev-only')

# Payment Gateway Settings
if DEBUG:
    STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY_TEST', default='')
    STRIPE_PUBLISHABLE_KEY = os.environ.get('STRIPE_PUBLISHABLE_KEY_TEST', default='')
    STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET_TEST', default='')
else:
    STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY_PROD', default='')
    STRIPE_PUBLISHABLE_KEY = os.environ.get('STRIPE_PUBLISHABLE_KEY_PROD', default='')
    STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET_PROD', default='')

ALLOWED_HOSTS = ["math-star.de", "www.math-star.de", "backend.math-star.de","127.0.0.1","localhost:3000"]



# Application definition

INSTALLED_APPS = [
    "unfold",
    "unfold.contrib.filters",   # optional: sidebar filters
    "unfold.contrib.forms",     # optional: better form rendering
    "unfold.contrib.inlines",   # optional: stacked/tabular inlines
    "unfold.contrib.guardian",
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    #local apps
    'apps.user', 
    'apps.subscriptions',
    'apps.practice',
    'apps.cms',

    # Google login
    'django.contrib.sites',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'rest_framework.authtoken',
    'dj_rest_auth',
    'dj_rest_auth.registration',


    # third party apps
    'corsheaders',
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',

]
SITE_ID = 1

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware', 
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    #google login
    "allauth.account.middleware.AccountMiddleware",
]

if DEBUG:
    CORS_ALLOW_ALL_ORIGINS = True

CORS_ALLOWED_ORIGINS = [
    'https://math-star.de','http://localhost:3000'
]
CORS_ALLOW_CREDENTIALS = True


CORS_ALLOW_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]

ROOT_URLCONF = 'project.urls'


REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework.authentication.SessionAuthentication',  
        'rest_framework_simplejwt.authentication.JWTAuthentication', 
    ),
}



SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=60),
    'ROTATE_REFRESH_TOKENS': False,
    'BLACKLIST_AFTER_ROTATION': True,
}

# STATICFILES_DIRS=
AUTH_USER_MODEL = 'user.User'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / "templates"],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'project.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST'),
        'PORT': '5432',
    }
}

# For sqlite (development)
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }

# Email configuration (same for both environments)
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = os.getenv("EMAIL_HOST")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True") == "True"
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL")
# DEFAULT_FROM_EMAIL="Math-Star Support <kontakt@math-star.de>"


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [os.path.join(BASE_DIR, "static")]
STATIC_URL = 'static/'


MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Trust ngrok HTTPS origins and honor proxy headers
# Required to avoid "Origin checking failed" when accessing via https://<subdomain>.ngrok-free.app
CSRF_TRUSTED_ORIGINS = [
    "https://math-star.de",
    "https://www.math-star.de",
]

# CSRF_COOKIE_SECURE = True
# CSRF_COOKIE_HTTPONLY = False
# CSRF_COOKIE_SAMESITE = 'None'
# # Tell Django to respect the X-Forwarded-Proto header set by ngrok/reverse proxies
# SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
# USE_X_FORWARDED_HOST = True






#Add for google login

ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_LOGIN_METHODS = {'email'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'optional'

REST_USE_JWT = True


SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'APP': {
            'client_id': os.getenv('GOOGLE_CLIENT_ID'),
            'secret': os.getenv('GOOGLE_CLIENT_SECRET'),
            'key': ''
        },
        'SCOPE': ['openid', 'profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online'},
    }
}


CELERY_BROKER_URL = 'redis://localhost:6379/0' 
CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'


FRONTEND_URL = os.environ.get('FRONTEND_URL', 'https://math-star.de/')


#for stripe logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
}



UNFOLD = {
    "SITE_TITLE": "Math Practice Admin",
    "SITE_HEADER": "Math Practice Administration",
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "User Management",
                "collapsible": True,
                "items": [
                    {
                        "title": "Users",
                        "link": "/admin/user/user/",
                    },
                    {
                        "title": "UserProfiles",
                        "link": "/admin/user/profile/",
                    },
                    {
                        "title": "Rewards", 
                        "link": "/admin/user/reward/",
                    },
                    {
                        "title": "User Achievements",
                        "link": "/admin/user/userachievement/",
                    },
                    {
                        "title": "Achievements",
                        "link": "/admin/user/achievement/",
                    },
                ],
            },
            {
                "title": "Subscription & Billing",
                "collapsible": True,
                "items": [
                    {
                        "title": "User Subscriptions",
                        "link": "/admin/subscriptions/usersubscription/",
                    },
                    {
                        "title": "Stripe Customers",
                        "link": "/admin/subscriptions/stripecustomer/",
                    },
                    {
                        "title": "Payment Methods",
                        "link": "/admin/subscriptions/paymentmethod/",
                    },
                    {
                        "title": "Billing History",
                        "link": "/admin/subscriptions/billinghistory/",
                    },
                ],
            },
            {
                "title": "Practice Data",
                "collapsible": True,
                "items": [
                    {
                        "title": "Challenges",
                        "link": "/admin/practice/challenge/",
                    },
                    {
                        "title": "Question Sets", 
                        "link": "/admin/practice/questionset/",
                    },
                ],
            },
        ],
    },
}

