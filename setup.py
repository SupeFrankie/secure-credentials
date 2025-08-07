import os
import django
from cryptography.fernet import Fernet
from credentials.services import generate_encryption_key

print("🚀 Setting up Strathmore ICT Coding Challenge - Django Implementation")
print("=" * 60)

# generate .env if not found
env_path = '.env'
if not os.path.exists(env_path):
    print("📄 .env not found. Creating .env file...")
    try:
        with open('.env.example', 'r') as example:
            content = example.read()
        
        key = Fernet.generate_key().decode()
        content = content.replace('ENCRYPTION_KEY=', f'ENCRYPTION_KEY={key}')
        
        with open(env_path, 'w') as env_file:
            env_file.write(content)
        
        print("✅ Encryption key generated and saved to .env")
    except FileNotFoundError:
        print("❌ .env.example file not found. Cannot generate .env.")
        exit(1)

# set Django settings and initialize
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'secure_credentials.settings')
django.setup()

# setup steps
steps = [
    ("📦 Installing dependencies", "pip install -r requirements.txt"),
    ("🔐 Generating encryption key", generate_encryption_key),
    ("🗄️  Running migrations", "python manage.py migrate"),
    ("👤 Creating admin user", "python manage.py create_admin"),
    ("🧪 Setting up test data", "python manage.py setup_test_data"),
    ("📁 Collecting static files", "python manage.py collectstatic --noinput"),
    ("✅ Setup complete!", None)
]

for step_name, command in steps:
    print(f"\n{step_name}")
    print("-" * 40)
    
    if command is None:
        break
    elif callable(command):
        command()
    else:
        os.system(command)

# output if successful
print("\n🎉 Setup completed successfully!")
print("\nDefault login credentials:")
print("👤 Admin: admin@strathmore.edu / Admin@123")
print("👤 Test User: john@strathmore.edu / Password123")
print("\nTo start the development server:")
print("🌐 python manage.py runserver")
