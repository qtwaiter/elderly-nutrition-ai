from app.core.security import get_password_hash, verify_password

password = "password123"
hash = get_password_hash(password)
print(f"Hash: {hash}")
print(f"Verify same: {verify_password(password, hash)}")
print(f"Verify wrong: {verify_password('wrongpass', hash)}")
