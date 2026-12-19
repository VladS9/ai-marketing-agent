import os
from dotenv import load_dotenv

load_dotenv()

# Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Database
DATABASE_URL = os.getenv("DATABASE_URL")

# WhatsApp
WHATSAPP_API_TOKEN = os.getenv("WHATSAPP_API_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

# App
APP_SECRET_KEY = os.getenv("APP_SECRET_KEY")
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# Agent Settings
MAX_MESSAGES_PER_DAY = 200
MIN_DELAY_BETWEEN_MESSAGES = 30
MAX_DELAY_BETWEEN_MESSAGES = 90
MAX_FOLLOW_UPS = 3