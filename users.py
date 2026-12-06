import os
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

USERS = {
    "admin": {
        "nama": "Eliazar Yasta Prarindra",
        "password": generate_password_hash(os.environ["ADMIN_PASSWORD"]),
        "role": "admin",
    },
    "pelanggan": {
        "nama": "Pelanggan Uji",
        "password": generate_password_hash(os.environ["PELANGGAN_PASSWORD"]),
        "role": "pelanggan",
    },
}