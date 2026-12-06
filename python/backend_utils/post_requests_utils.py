import bcrypt

def hash_password(body_as_a_dict):
    """Hashes the 'password' field of a dict using bcrypt."""
    password = body_as_a_dict["password"]
    
    # bcrypt requires bytes
    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    
    # Store the hash as a string (common practice)
    user_email_and_hashed_password_dict = dict()
    user_email_and_hashed_password_dict["user_email"] = body_as_a_dict["user_email"]
    user_email_and_hashed_password_dict["password"] = password_hash.decode("utf-8")
    
    return user_email_and_hashed_password_dict
    
import json
    
def verify_password(plain_password, stored_hash):
   verdict = bcrypt.checkpw(
        plain_password.encode("utf-8"),
        stored_hash.encode("utf-8"))

   return verdict
