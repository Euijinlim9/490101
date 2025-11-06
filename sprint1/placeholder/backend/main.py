# ---------- FastAPI / API Framework ----------
from fastapi import FastAPI, Form, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi import Query

# ---------- Security / Utilities ----------
from jwt import PyJWTError
import bcrypt, secrets, jwt

# ---------- Database / Environment ----------
from dotenv import load_dotenv
from database import supabase

# ---------- Email ----------
from email.mime.text import MIMEText
import smtplib

# ---------- Utilities ----------
from datetime import datetime, timedelta, timezone
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from pydantic import BaseModel
from typing import List, Union
import requests
import os, re


# ------------------ App Initialization ------------------
load_dotenv()
print("DEBUG JWT_SECRET:", os.getenv("JWT_SECRET"))

app = FastAPI()
# ------------ Profile Picture Upload Setup -------------
from fastapi.staticfiles import StaticFiles
import os

# Create upload folder if it doesn’t exist
os.makedirs("uploads/profile_pictures", exist_ok=True)

# Mount the uploads folder for serving files
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

#---------------------- uc-040---------------
from datetime import date, datetime, timedelta, timezone
from typing import Optional, Dict, Any, List
from apscheduler.schedulers.background import BackgroundScheduler

# ------------------ CORS Middleware ------------------
FRONTENDS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    # add any others you use:
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTENDS,     # ✅ explicit, not "*"
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],         # includes "authorization"
)

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

class ReorderItem(BaseModel):
    id: Union[int, str]
    category: str
    order_index: int

class ReorderPayload(BaseModel):
    items: List[ReorderItem]

class JobReorderItem(BaseModel):
    id: Union[int, str]
    status: str  # Match the frontend field name
    order_index: int

class JobReorderPayload(BaseModel):
    items: List[JobReorderItem]

# ==========================================================
# =                    ERROR HANDLING                      =
# ==========================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    # Standardized error response format for all HTTP exceptions
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "data": None,
            "message": exc.detail
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    # Handle 500 errors with server-side logging and generic user message
    # Log the actual error server-side
    print(f"[500 ERROR] {str(exc)}")
    print(f"[500 ERROR] Path: {request.url.path}")
    print(f"[500 ERROR] Method: {request.method}")
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "data": None,
            "message": "Internal server error"
        }
    )

# ==========================================================
# =                         FUNCTIONS                      =
# ==========================================================

# ------------------ Email Validation ------------------
def is_valid_email(email: str) -> bool:
    return re.match(r"[^@]+@[^@]+\.[^@]+", email) is not None # Regex for email validation - returns true if valid

# ------------------ Password Validation ------------------
def is_valid_password(password: str) -> bool:
    pattern = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$" # Regex for at least 8 chars, 1 upper, 1 lower, 1 digit
    return re.match(pattern, password) is not None # Returns True if password matches criteria

# ------------------ Password Hashing using bcrypt ------------------
def hash_password(password: str) -> str:
    # hashes encoded password with random salt and decodes to string to store in DB
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode() 

# ------------------ Password Verification ------------------
def verify_password(password: str, hashed: str) -> bool:
    # compares user input password with hashed password (converts both to bytes for comparison)
    return bcrypt.checkpw(password.encode(), hashed.encode())

# ------------------ Email Sending ------------------
def send_reset_email(to_email: str, token: str):
    # Sets up email parameters (sender/password/frontend URL)
    sender = os.getenv("EMAIL_USER")
    password = os.getenv("EMAIL_PASS")
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")

    # Builds email reset link 
    reset_link = f"{frontend_url}/reset-password?token={token}"

    # Email body content 
    subject = "Password Reset Request - ATS for Candidates"
    body = f"""
    Hello,

    You recently requested to reset your password for your ATS for Candidates account.
    Please click the link below to reset your password:

    {reset_link}

    This link will expire in 1 hour.

    If you did not request this, you can safely ignore this email.

    Regards,
    ATS for Candidates Team
    """

    # Creates the email message/contents
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = f"ATS for Candidates <{sender}>"
    msg["To"] = to_email

    try:
        # Connects to SMTP server over SSL and sends email
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(sender, password)
            smtp.send_message(msg)
        print(f"[EMAIL SENT] Reset link sent to {to_email}")
    except Exception as e:
        print(f"[EMAIL ERROR] Could not send to {to_email}: {e}")

#------------------sending deadline email------------------------
def send_deadline_email(to_email: str, job_title: str, company: str, deadline_str: str, days_left: int):
    sender = os.getenv("EMAIL_USER")
    password = os.getenv("EMAIL_PASS")

    subject = f"Reminder: '{job_title}' at {company} due in {days_left} day(s)"
    body = f"""
    Heads up!

    Your application for "{job_title}" at {company} is due on {deadline_str}
    (in {days_left} day{'s' if days_left != 1 else ''}).

    Good luck!
    """

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = f"ATS for Candidates <{sender}>"
    msg["To"] = to_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(sender, password)
            smtp.send_message(msg)
        print(f"[DEADLINE EMAIL] to {to_email} for {job_title} @ {company}")
    except Exception as e:
        print(f"[EMAIL ERROR] deadline mail to {to_email} failed: {e}")


#----------------------------sends reminder emails---------------

def _jobs_due_on(target: date):
    # fetch all jobs with deadline == target day (string match ok)
    target_str = target.isoformat()
    resp = (
        supabase.table("jobs")
        .select("id, user_id, job_title, company_name, application_deadline")
        .eq("application_deadline", target_str)
        .execute()
    )
    return resp.data or []

def _get_user_email(user_id: str) -> Optional[str]:
    resp = supabase.table("users").select("email").eq("id", user_id).limit(1).execute()
    if resp.data:
        return resp.data[0].get("email")
    return None

def check_and_send_deadline_reminders():
    """Run once daily: email users whose jobs are due in exactly 3 days."""
    today = date.today()
    target = today + timedelta(days=3)
    jobs = _jobs_due_on(target)
    for j in jobs:
        email = _get_user_email(j["user_id"])
        if not email:
            continue
        send_deadline_email(
            to_email=email,
            job_title=j.get("job_title") or "Job application",
            company=j.get("company_name") or "",
            deadline_str=target.isoformat(),
            days_left=3,
        )

# start background scheduler
scheduler = BackgroundScheduler(timezone="UTC")
scheduler.add_job(check_and_send_deadline_reminders, "cron", hour=9, minute=0)  # daily 09:00 UTC
scheduler.start()




# ------------------ JWT Configuration ------------------
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60 * 24

def create_access_token(user_id: str) -> str:
    expiration = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRATION_MINUTES)
    payload = {
        "sub": user_id,
        "exp": expiration,
        "iat": datetime.now(timezone.utc),
        "type": "access"
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(authorization: str = Header(...)) -> Dict[str, Any]:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    token = authorization.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()

    if not token:
        raise HTTPException(status_code=401, detail="Empty token")
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token payload")
        
        resp = supabase.table("users").select("*").eq("id", user_id).execute()
        if not resp.data:
            raise HTTPException(status_code=401, detail="User not found")
        
        return resp.data[0]
        
    except PyJWTError as e:
        # SignatureExpiredError, InvalidTokenError, etc.
        raise HTTPException(status_code=401, detail=f"Invalid or expired token: {str(e)}")
    except Exception as e:
        # Bubble up to your general_exception_handler
        raise e
# ------------------ Alternate Auth Dependency (for internal use) ------------------
async def get_current_user_dep(authorization: str = Header(...)) -> Dict[str, Any]:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    token = authorization.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Empty token")

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token payload")

        resp = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
        if not resp.data:
            raise HTTPException(status_code=401, detail="User not found")

        return resp.data[0]

    except PyJWTError as e:
        raise HTTPException(status_code=401, detail=f"Invalid or expired token: {str(e)}")

# ==========================================================
# =                        ROUTES                          =
# ==========================================================

# ------------------ User Registration ------------------
@app.post("/api/auth/register")
async def register_user(
    # Read values from form data
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
):
    
    email = email.lower()

    # Validate inputs like email, password, and matching passwords
    if not is_valid_email(email):
        raise HTTPException(status_code=400, detail="Invalid email format.")
    if not is_valid_password(password):
        raise HTTPException(status_code=400, detail="Weak password.")
    if password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    # Check existing email in database
    existing = supabase.table("users").select("id").eq("email", email).execute()
    if existing.data:
        raise HTTPException(status_code=400, detail="Email already registered.")

    # Hash password and insert new user into database
    hashed_pw = hash_password(password)
    user_data = {
        "email": email,
        "password": hashed_pw,
        "first_name": first_name,
        "last_name": last_name,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = supabase.table("users").insert(user_data).execute()

    if result.data:
        user_id = result.data[0]["id"]
        token = create_access_token(user_id)
        
        return JSONResponse(
            status_code=201,
            content={
                "success": True,
                "message": "Registration successful!",
                "data": {
                    "token": token,
                    "user": {
                        "id": user_id,
                        "email": email,
                        "first_name": first_name,
                        "last_name": last_name,
                    }
                }
            }
        )
    else:
        raise HTTPException(status_code=500, detail="Registration failed")



# ==========================================================
# =                     PROFILE PICTURE                    =
# ==========================================================

from PIL import Image
from fastapi import UploadFile, File

@app.post("/api/users/me/profile-picture")
async def upload_profile_picture(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    valid_types = ["image/jpeg", "image/png", "image/gif"]
    if file.content_type not in valid_types:
        raise HTTPException(status_code=400, detail="Invalid file type")

    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 5MB)")

    filename = f"{current_user['id']}_{file.filename}"
    filepath = os.path.join("uploads/profile_pictures", filename)

    with open(filepath, "wb") as f:
        f.write(contents)

    try:
        if file.content_type != "image/gif":
            img = Image.open(filepath)
            img.thumbnail((256, 256))
            img.save(filepath)
        else:
            print("[INFO] Skipping resize for GIF to preserve animation.")
    except Exception as e:
        print(f"[WARN] Resize failed: {e}")

    # Optional: update Supabase user record
    supabase.table("users").update(
        {"picture": f"/uploads/profile_pictures/{filename}"}
    ).eq("id", current_user["id"]).execute()

    return JSONResponse({
        "success": True,
        "message": "Profile picture uploaded successfully",
        "file_url": f"/uploads/profile_pictures/{filename}"
    })


@app.delete("/api/users/me/profile-picture")
async def delete_profile_picture(current_user: dict = Depends(get_current_user)):
    user_pic = current_user.get("picture")
    if not user_pic:
        raise HTTPException(status_code=404, detail="No profile picture to delete")

    file_path = user_pic.lstrip("/")
    if os.path.exists(file_path):
        os.remove(file_path)

    supabase.table("users").update({"picture": None}).eq("id", current_user["id"]).execute()
    return {"success": True, "message": "Profile picture removed"}

# ------------------ User Login ------------------
@app.post("/api/auth/login")
async def login(email: str = Form(...), password: str = Form(...)):
    # looks up user by email in database
    resp = supabase.table("users").select("*").eq("email", email).limit(1).execute()
    user = (resp.data or [None])[0]

    # verifies user exists and password matches hashed password in database
    if not user or not verify_password(password, user.get("password", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    # generates a session token for user authentication and returns user info to frontend
    token = create_access_token(user["id"])
    return {
        "success": True,
        "data": {
            "token": token,
            "user": {
                "id": user["id"],
                "email": user["email"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
                "role": user.get("role", "user"),
            },
        },
        "message": "Login successful"
    }

# ------------------ Password Reset ------------------
@app.post("/api/auth/request-reset")
async def request_reset(email: str = Form(...)):
    generic_msg = {
        "success": True,
        "message": "A reset link has been sent.",
        "data": None
    }

    # make sures email is valid and exists in database
    if not is_valid_email(email):
        return JSONResponse(content=generic_msg)
	
	# Check if email exists in database
    resp = supabase.table("users").select("*").eq("email", email).execute()
    if not resp.data:
        return JSONResponse(content=generic_msg)

    # Generate reset token and expiration time (1 hour from now)
    token = secrets.token_urlsafe(32)
    expires = (datetime.utcnow() + timedelta(hours=1)).isoformat()

    # Store token and expiration in database
    supabase.table("users").update({
        "reset_token": token,
        "reset_expires_at": expires
    }).eq("email", email).execute()

    # Send the email to the requesting user
    send_reset_email(email, token)

    return JSONResponse(content=generic_msg)

@app.get("/auth/google/login")
async def google_login():
    """Redirects the user to Google's OAuth 2.0 consent page."""
    redirect_uri = "http://127.0.0.1:8000/auth/google/callback"
    scope = "openid email profile"
    auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={GOOGLE_CLIENT_ID}"
        f"&redirect_uri={redirect_uri}"
        f"&response_type=code"
        f"&scope={scope}"
    )
    return RedirectResponse(auth_url)

@app.get("/auth/google/callback")
async def google_callback(code: str):
    """Handles Google's callback after user consents."""
    # 1Exchange authorization code for access token
    token_resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": "http://127.0.0.1:8000/auth/google/callback",
        },
    )
    token_data = token_resp.json()
    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=400, detail="Failed to obtain Google access token")

    # Fetch user info from Google
    user_info = requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
    ).json()

    email = user_info.get("email")
    name = user_info.get("name", "")
    picture = user_info.get("picture", "")

    if not email:
        raise HTTPException(status_code=400, detail="No email found from Google")

    # 3️⃣ Check if user already exists
    existing = supabase.table("users").select("*").eq("email", email).execute()

    if existing.data:
        user_id = existing.data[0]["id"]
    else:
        first_name, last_name = (name.split(" ", 1) + [""])[:2]
        result = supabase.table("users").insert({
            "email": email,
            "first_name": first_name,
            "last_name": last_name,
            "picture": picture,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "password": None  # No password for OAuth users
        }).execute()
        user_id = result.data[0]["id"]

    # Generate JWT and redirect to frontend
    token = create_access_token(user_id)
    redirect_url = f"{FRONTEND_URL}/profile/overview?token={token}"
    return RedirectResponse(redirect_url)

@app.get("/auth/github/login")
async def github_login():
    """Redirect user to GitHub OAuth consent page."""
    redirect_uri = "http://127.0.0.1:8000/auth/github/callback"
    auth_url = (
        "https://github.com/login/oauth/authorize"
        f"?client_id={GITHUB_CLIENT_ID}"
        f"&redirect_uri={redirect_uri}"
        "&scope=read:user user:email"
    )
    return RedirectResponse(auth_url)

@app.get("/auth/github/callback")
async def github_callback(code: str):
    """Handles GitHub OAuth callback and user creation."""
    # Exchange code for access token
    token_resp = requests.post(
        "https://github.com/login/oauth/access_token",
        data={
            "client_id": GITHUB_CLIENT_ID,
            "client_secret": GITHUB_CLIENT_SECRET,
            "code": code,
            "redirect_uri": "http://127.0.0.1:8000/auth/github/callback",
        },
        headers={"Accept": "application/json"},
    )
    token_data = token_resp.json()
    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=400, detail="Failed to obtain GitHub access token")

    # Get user info from GitHub
    user_info = requests.get(
        "https://api.github.com/user",
        headers={"Authorization": f"Bearer {access_token}"}
    ).json()

    email_info = requests.get(
        "https://api.github.com/user/emails",
        headers={"Authorization": f"Bearer {access_token}"}
    ).json()

    email = user_info.get("email")
    if not email and isinstance(email_info, list):
        primary = next((e for e in email_info if e.get("primary")), None)
        email = primary.get("email") if primary else None

    if not email:
        raise HTTPException(status_code=400, detail="GitHub account has no public email")

    username = user_info.get("login", "")
    avatar = user_info.get("avatar_url", "")

    # Check if user exists or create new
    existing = supabase.table("users").select("*").eq("email", email).execute()

    if existing.data:
        user_id = existing.data[0]["id"]
    else:
        result = supabase.table("users").insert({
            "email": email,
            "first_name": username,
            "last_name": "",
            "picture": avatar,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "password": None  # No password for OAuth users
        }).execute()
        user_id = result.data[0]["id"]

    # Generate JWT and redirect to frontend
    token = create_access_token(user_id)
    redirect_url = f"{FRONTEND_URL}/profile/overview?token={token}"
    return RedirectResponse(redirect_url)

# ------------------ Password Reset Confirmation ------------------
@app.post("/api/auth/reset-password")
async def reset_password(
    token: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
):

    # Validate new password and matching passwords
    if new_password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
    if not is_valid_password(new_password): 
        raise HTTPException(status_code=400, detail="Weak password.")

    # Verify token and user
    resp = supabase.table("users").select("*").eq("reset_token", token).limit(1).execute()
    user = (resp.data or [None])[0]
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired token.")
    
    # Check if token is expired
    expires_at = user.get("reset_expires_at")
    if not expires_at or datetime.utcnow() > datetime.fromisoformat(expires_at):
        raise HTTPException(status_code=400, detail="Reset link expired.")

    # Hash the updated password and update user record in database
    hashed_pw = hash_password(new_password)
    supabase.table("users").update({
        "password": hashed_pw,
        "reset_token": None,
        "reset_expires_at": None,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }).eq("id", user["id"]).execute()

    # Automatically log in user (generate new session token)
    session_token = create_access_token(user["id"])

    return {
        "success": True,
        "message": "Password successfully reset! You are now logged in.",
        "data": {
            "token": session_token,
            "user": {
                "id": user["id"],
                "email": user["email"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
            },
        }
    }

# ------------------ User Logout ------------------
@app.post("/api/auth/logout")
async def logout():
    # Logs out the current user by returning a confirmation message.
    return {
        "success": True,
        "message": "Logged out successfully",
        "data": None
    }


# ------------------ Get Any User (Admin or Owner Only) ------------------
@app.get("/api/users/by-id/{user_id}")
async def get_user_by_id(user_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if current_user["id"] != user_id and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: cannot access another user's profile")

    resp = supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
    if not resp.data:
        raise HTTPException(status_code=404, detail="User not found")

    user_data = resp.data[0]
    user_data.pop("password", None)
    user_data.pop("reset_token", None)
    user_data.pop("reset_expires_at", None)

    return {"success": True, "data": user_data, "message": "User profile retrieved successfully"}
# --------------------- Profile Endpoints -----------------------
# ------------------ Get User ------------------
@app.get("/api/users/me")
async def get_current_user_profile(authorization: str = Header(...)) -> Dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization format")

    token = authorization.replace("Bearer ", "").strip()
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token payload")

        resp = supabase.table("users").select("*").eq("id", user_id).execute()
        if not resp.data:
            raise HTTPException(status_code=401, detail="User not found")

        user = resp.data[0]
        return {
            "id": user["id"],
            "email": user["email"],
            "first_name": user.get("first_name"),
            "last_name": user.get("last_name"),
            "phone": user.get("phone"),  # added
            "location_city": user.get("location_city"),  # added
            "location_state": user.get("location_state"),  # added
            "professional_headline": user.get("professional_headline"),  # added
            "bio_summary": user.get("bio_summary"),  # added
            "industry": user.get("industry"),  # added
            "experience_level": user.get("experience_level"),  # added
            "picture": user.get("picture"),
            "created_at": user.get("created_at"),
            "updated_at": user.get("updated_at"),
            "has_password": bool(user.get("password")),
        }

    except PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

# ------------------------ Update User --------------------
@app.put("/api/users/me")
async def update_current_user_profile(
    first_name: str = Form(None),
    last_name: str = Form(None),
    email: str = Form(None),
    phone: str = Form(None),
    location_city: str = Form(None),
    location_state: str = Form(None),
    professional_headline: str = Form(None),
    bio_summary: str = Form(None),
    industry: str = Form(None),
    experience_level: str = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    try:
        update_data = {}
        
        # Required fields validation
        if first_name is not None:
            if not first_name.strip():
                raise HTTPException(status_code=400, detail="First name is required")
            update_data["first_name"] = first_name.strip()
            
        if last_name is not None:
            if not last_name.strip():
                raise HTTPException(status_code=400, detail="Last name is required")
            update_data["last_name"] = last_name.strip()
        
        # Optional fields
        if email is not None:
            if not email.strip():
                raise HTTPException(status_code=400, detail="Email is required")
            elif not is_valid_email(email):
                raise HTTPException(status_code=400, detail="Invalid email format")
            update_data["email"] = email.strip()
            
        if phone is not None:
            update_data["phone"] = phone.strip() if phone.strip() else None
            
        if location_city is not None:
            update_data["location_city"] = location_city.strip() if location_city.strip() else None
            
        if location_state is not None:
            update_data["location_state"] = location_state.strip() if location_state.strip() else None
            
        if professional_headline is not None:
            update_data["professional_headline"] = professional_headline.strip() if professional_headline.strip() else None
            
        # Bio with 500 character limit
        if bio_summary is not None:
            bio = bio_summary.strip() if bio_summary.strip() else None
            if bio and len(bio) > 500:
                raise HTTPException(status_code=400, detail="Bio summary cannot exceed 500 characters")
            update_data["bio_summary"] = bio
            
        if industry is not None:
            update_data["industry"] = industry.strip() if industry.strip() else None
            
        # Experience level validation
        if experience_level is not None:
            valid_levels = ["Entry", "Mid", "Senior", "Executive"]
            if experience_level and experience_level not in valid_levels:
                raise HTTPException(status_code=400, detail="Invalid experience level")
            update_data["experience_level"] = experience_level
        
        if not update_data:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        resp = supabase.table("users").update(update_data).eq("id", current_user["id"]).execute()
        
        if not resp.data:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "success": True,
            "data": resp.data[0],
            "message": "Basic profile updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to update profile")


# ------------- Delete User --------------
@app.delete("/api/users/me")
async def delete_current_user_profile(
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    form = await request.form()
    password = form.get("password")

    # Get password (if any)
    user_resp = supabase.table("users").select("password").eq("id", current_user["id"]).execute()
    if not user_resp.data:
        raise HTTPException(status_code=404, detail="User not found")

    hashed_pw = user_resp.data[0].get("password")

    # OAuth user (no password)
    if not hashed_pw:
        supabase.table("users").delete().eq("id", current_user["id"]).execute()
        return {"success": True, "message": "OAuth account deleted successfully."}

    # Local user requires password
    if not password:
        raise HTTPException(status_code=400, detail="Password required to delete local account")

    if not verify_password(password, hashed_pw):
        raise HTTPException(status_code=401, detail="Invalid password")

    supabase.table("users").delete().eq("id", current_user["id"]).execute()
    return {"success": True, "message": "Account deleted successfully."}

# ---------------------------- Employment Endpoints ----------------------------
# -------------------- Get Employment History --------------------
@app.get("/api/users/me/employment")
async def get_current_user_employment(current_user: Dict[str, Any] = Depends(get_current_user)):
    resp = supabase.table("employment_history").select("*").eq("user_id", current_user["id"]).execute()
    return {
        "success": True,
        "data": resp.data,
        "message": "Employment history retrieved successfully"
    }

# -------------------- Add User Employment --------------------
@app.post("/api/users/me/employment")
async def add_current_user_profile_employment(
    job_title: str = Form(...),
    company_name: str = Form(...),
    location: str = Form(None),
    start_date: str = Form(...),
    end_date: str = Form(None),
    is_current: bool = Form(False),
    description: str = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    # Validation
    if not job_title or not company_name or not start_date:
        raise HTTPException(status_code=400, detail="Missing required fields")

    # Ensure valid date order
    try:
        start_dt = datetime.fromisoformat(start_date)
        if end_date:
            end_dt = datetime.fromisoformat(end_date)
            if end_dt < start_dt:
                raise HTTPException(status_code=400, detail="End date cannot be before start date")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")

    # Insert
    new_job = {
        "user_id": current_user["id"],
        "job_title": job_title,
        "company_name": company_name,
        "location": location,
        "start_date": start_date,
        "end_date": end_date if not is_current else None,
        "is_current": is_current,
        "description": description[:1000] if description else None,
    }

    result = supabase.table("employment_history").insert(new_job).execute()
    return {
        "success": True,
        "data": result.data[0],
        "message": "Employment entry added successfully"
    }

# -------------------- Update User Employment --------------------
@app.put("/api/users/me/employment/{employment_id}")
async def update_current_user_employment(
    employment_id: str,
    job_title: str = Form(None),
    company_name: str = Form(None),
    location: str = Form(None),
    start_date: str = Form(None),
    end_date: str = Form(None),
    is_current: bool = Form(None),
    description: str = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    # Validate ID
    if not employment_id or employment_id == "undefined":
        raise HTTPException(status_code=400, detail="Invalid employment ID")

    update_fields = {}

    # Only update fields that are not None
    if job_title:
        update_fields["job_title"] = job_title
    if company_name:
        update_fields["company_name"] = company_name
    if location:
        update_fields["location"] = location
    if start_date:
        update_fields["start_date"] = start_date

    # Handle end_date properly
    if is_current:
        # Current job → set end_date = None in DB
        update_fields["end_date"] = None
    elif end_date:
        update_fields["end_date"] = end_date

    if is_current is not None:
        update_fields["is_current"] = is_current
    if description:
        update_fields["description"] = description[:1000]

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()

    # Run the update
    result = (
        supabase.table("employment_history")
        .update(update_fields)
        .eq("id", employment_id)
        .eq("user_id", current_user["id"])
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Employment record not found")

    return {
        "success": True,
        "data": result.data[0],
        "message": "Employment updated successfully"
    }

# -------------------- Delete User Employment ---------------------
@app.delete("/api/users/me/employment/{employment_id}")
async def delete_current_user_employment(employment_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    result = supabase.table("employment_history").delete().eq("id", employment_id).eq("user_id", current_user["id"]).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Employment record not found or already deleted")

    return {"success": True, "data": None, "message": "Employment entry deleted successfully"}

# ---------------------------- Skills Endpoints ----------------------------
@app.get("/api/users/me/skills")
async def get_current_user_skill(current_user: Dict[str, Any] = Depends(get_current_user_dep)):
    resp = (
        supabase.table("skills")
        .select("*")
        .eq("user_id", current_user["id"])
        .order("category")
        .order("order_index")
        .order("name")
        .execute()
    )
    return {"success": True, "data": resp.data or [], "message": "Skills retrieved successfully"}

@app.post("/api/users/me/skills")
async def add_current_user_skill(
    name: str = Form(...),
    level: str = Form(...),
    category: str = Form(...),
    current_user: Dict[str, Any] = Depends(get_current_user_dep),
):
    if not name or not level or not category:
        raise HTTPException(status_code=400, detail="All fields are required")
    allowed_levels = {"Beginner", "Intermediate", "Advanced", "Expert"}
    allowed_categories = {"Technical", "Soft Skills", "Languages", "Industry-Specific"}
    if level not in allowed_levels:
        raise HTTPException(status_code=400, detail="Invalid proficiency level")
    if category not in allowed_categories:
        raise HTTPException(status_code=400, detail="Invalid skill category")
    name_clean = name.strip()
    if not name_clean:
        raise HTTPException(status_code=400, detail="Skill name is required")
    name_norm = name_clean.lower()
    dup = (
        supabase.table("skills")
        .select("id")
        .eq("user_id", current_user["id"])
        .eq("name_norm", name_norm)
        .limit(1)
        .execute()
    )
    if dup.data:
        raise HTTPException(status_code=409, detail="Duplicate skill not allowed")
    now = datetime.now(timezone.utc).isoformat()
    new_skill = {
        "user_id": current_user["id"],
        "name": name_clean,
        "level": level,
        "proficiency": level,
        "category": category,
        "order_index": 1_000_000,
        "created_at": now,
        "updated_at": now,
    }
    result = supabase.table("skills").insert(new_skill).execute()
    return {"success": True, "data": result.data[0] if result.data else None, "message": "Skill added successfully"}

@app.put("/api/users/me/skills/{skill_id}")
async def update_current_user_skill(
    skill_id: str,
    name: Optional[str] = Form(None),
    level: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    order_index: Optional[int] = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user_dep),
):
    if not skill_id or skill_id == "undefined":
        raise HTTPException(status_code=400, detail="Invalid skill ID")

    update_fields: Dict[str, Any] = {}

    if name is not None:
        name_clean = name.strip()
        if not name_clean:
            raise HTTPException(status_code=400, detail="Skill name cannot be empty")

        # Duplicate check against the generated column (OK to read, just don't write to it)
        name_norm = name_clean.lower()
        dup = (
            supabase.table("skills")
            .select("id")
            .eq("user_id", current_user["id"])
            .eq("name_norm", name_norm)        # ✅ query is fine
            .neq("id", skill_id)
            .limit(1)
            .execute()
        )
        if dup.data:
            raise HTTPException(status_code=409, detail="Duplicate skill not allowed")

        update_fields["name"] = name_clean       # ❌ don't set name_norm here

    if level is not None:
        allowed_levels = {"Beginner", "Intermediate", "Advanced", "Expert"}
        if level not in allowed_levels:
            raise HTTPException(status_code=400, detail="Invalid proficiency level")
        update_fields["level"] = level
        update_fields["proficiency"] = level

    if category is not None:
        allowed_categories = {"Technical", "Soft Skills", "Languages", "Industry-Specific"}
        if category not in allowed_categories:
            raise HTTPException(status_code=400, detail="Invalid skill category")
        update_fields["category"] = category

    if order_index is not None:
        try:
            update_fields["order_index"] = int(order_index)
        except Exception:
            raise HTTPException(status_code=400, detail="order_index must be an integer")

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()

    result = (
        supabase.table("skills")
        .update(update_fields)
        .eq("id", skill_id)
        .eq("user_id", current_user["id"])
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Skill not found or not owned by user")

    return {"success": True, "data": result.data[0], "message": "Skill updated successfully"}

@app.delete("/api/users/me/skills/{skill_id}")
async def delete_current_user_skill(skill_id: str, current_user: Dict[str, Any] = Depends(get_current_user_dep)):
    result = (
        supabase.table("skills")
        .delete()
        .eq("id", skill_id)
        .eq("user_id", current_user["id"])
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Skill not found or already deleted")
    return {"success": True, "data": None, "message": "Skill deleted successfully"}

# --------------------- Skill DnD ---------------------
class SkillUpdate(BaseModel):
    name: Optional[str] = None
    level: Optional[str] = None
    category: Optional[str] = None
    order_index: Optional[int] = None

@app.put("/api/users/me/skills/{skill_id}/reorder")
async def reorder_current_user_skill(
    skill_id: str,
    skill_update: SkillUpdate,  # JSON model
    current_user: Dict[str, Any] = Depends(get_current_user_dep),
):
    if not skill_id or skill_id == "undefined":
        raise HTTPException(status_code=400, detail="Invalid skill ID")

    update_fields: Dict[str, Any] = {}

    if skill_update.name is not None:
        name_clean = skill_update.name.strip()
        if not name_clean:
            raise HTTPException(status_code=400, detail="Skill name cannot be empty")

        name_norm = name_clean.lower()
        dup = (
            supabase.table("skills")
            .select("id")
            .eq("user_id", current_user["id"])
            .eq("name_norm", name_norm)
            .neq("id", skill_id)
            .limit(1)
            .execute()
        )
        if dup.data:
            raise HTTPException(status_code=409, detail="Duplicate skill not allowed")

        update_fields["name"] = name_clean

    if skill_update.level is not None:
        allowed_levels = {"Beginner", "Intermediate", "Advanced", "Expert"}
        if skill_update.level not in allowed_levels:
            raise HTTPException(status_code=400, detail="Invalid proficiency level")
        update_fields["level"] = skill_update.level
        update_fields["proficiency"] = skill_update.level

    if skill_update.category is not None:
        allowed_categories = {"Technical", "Soft Skills", "Languages", "Industry-Specific"}
        if skill_update.category not in allowed_categories:
            raise HTTPException(status_code=400, detail="Invalid skill category")
        update_fields["category"] = skill_update.category

    if skill_update.order_index is not None:
        try:
            update_fields["order_index"] = int(skill_update.order_index)
        except Exception:
            raise HTTPException(status_code=400, detail="order_index must be an integer")

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()

    result = (
        supabase.table("skills")
        .update(update_fields)
        .eq("id", skill_id)
        .eq("user_id", current_user["id"])
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Skill not found or not owned by user")

    return {"success": True, "data": result.data[0], "message": "Skill updated successfully"}


# ---------------------------- Education Endpoints ----------------------------
# ------------------------- Get User Education -------------------------
@app.get("/api/users/me/education")
async def get_current_user_education(current_user: Dict[str, Any] = Depends(get_current_user)):
    resp = (
        supabase.table("education_history")
        .select("*")
        .eq("user_id", current_user["id"])
        .order("is_current", desc=True)
        .order("end_year", desc=True)
        .order("end_month", desc=True)
        .order("start_year", desc=True)
        .order("start_month", desc=True)
        .execute()
    )
    return {
        "success": True,
        "count": len(resp.data),
        "data": resp.data,
        "message": "Education entries retrieved successfully"
    }

# ------------------------- Add User Education -------------------------
@app.post("/api/users/me/education")
async def add_current_user_education(
    institution: str = Form(...),
    degree_level: str = Form(...),
    field: str | None = Form(None),
    degree_type: str | None = Form(None),
    start_year: int | None = Form(None),
    start_month: int | None = Form(None),
    end_year: int | None = Form(None),
    end_month: int | None = Form(None),
    is_current: bool = Form(False),
    gpa: str | None = Form(None),
    show_gpa: bool = Form(True),
    honors: str | None = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    if not institution.strip() or not degree_level.strip():
        raise HTTPException(status_code=400, detail="Missing required fields")

    def norm(s: str | None) -> str | None:
        if s is None:
            return None
        s2 = s.strip()
        return s2 if s2 else None

    row = {
        "user_id": current_user["id"],
        "institution": institution.strip(),
        "degree_level": degree_level.strip(),
        "degree_type": norm(degree_type),
        "field": norm(field),
        "start_year": start_year,
        "start_month": start_month,
        "end_year": None if is_current else (end_year if end_year is not None else None),
        "end_month": None if is_current else (end_month if end_month is not None else None),
        "is_current": bool(is_current),
        "gpa": norm(gpa),
        "show_gpa": bool(show_gpa),
        "honors": norm(honors),
    }

    result = supabase.table("education_history").insert(row).execute()
    return {
        "success": True,
        "data": result.data[0],
        "message": "Education entry added successfully"
    }

# ------------------------- Update User Education -------------------------
@app.put("/api/users/me/education/{education_id}")
async def update_current_user_education(
    education_id: str,
    institution: str = Form(None),
    degree_level: str = Form(None),
    field: str = Form(None),
    degree_type: str = Form(None),
    start_year: int = Form(None),
    start_month: int = Form(None),
    end_year: int = Form(None),
    end_month: int = Form(None),
    is_current: bool = Form(None),
    gpa: str = Form(None),
    show_gpa: bool = Form(None),
    honors: str = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    if not education_id or education_id == "undefined":
        raise HTTPException(status_code=400, detail="Invalid education ID")

    def norm(s: str | None) -> str | None:
        if s is None:
            return None
        s2 = s.strip()
        return s2 if s2 else None

    update_fields: Dict[str, Any] = {}

    if institution is not None:  update_fields["institution"] = institution.strip()
    if degree_level is not None: update_fields["degree_level"] = degree_level.strip()
    if field is not None:        update_fields["field"] = norm(field)
    if degree_type is not None:  update_fields["degree_type"] = norm(degree_type)
    if start_year is not None:   update_fields["start_year"] = start_year
    if start_month is not None:  update_fields["start_month"] = start_month

    if is_current is True:
        update_fields["is_current"] = True
        update_fields["end_year"] = None
        update_fields["end_month"] = None
    else:
        if is_current is not None:
            update_fields["is_current"] = False
        if end_year is not None:  update_fields["end_year"] = end_year or None
        if end_month is not None: update_fields["end_month"] = end_month or None

    if gpa is not None:       update_fields["gpa"] = norm(gpa)
    if show_gpa is not None:  update_fields["show_gpa"] = bool(show_gpa)
    if honors is not None:    update_fields["honors"] = norm(honors)

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()

    result = (
        supabase.table("education_history")
        .update(update_fields)
        .eq("id", education_id)
        .eq("user_id", current_user["id"])
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Education record not found")

    return {
        "success": True,
        "data": result.data[0],
        "message": "Education updated successfully"
    }

# ------------------------- Delete User Education -------------------------
@app.delete("/api/users/me/education/{education_id}")
async def delete_current_user_education(education_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    result = (
        supabase.table("education_history")
        .delete()
        .eq("id", education_id)
        .eq("user_id", current_user["id"])
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Education record not found or already deleted")

    return {"success": True, "data": None, "message": "Education entry deleted successfully"}

# ---------------------------- Skills Endpoints ----------------------------
@app.get("/api/users/me/skills")
async def get_current_user_skill(current_user: Dict[str, Any] = Depends(get_current_user_dep)):
    resp = (
        supabase.table("skills")
        .select("*")
        .eq("user_id", current_user["id"])
        .order("category")
        .order("order_index")
        .order("name")
        .execute()
    )
    return {"success": True, "data": resp.data or [], "message": "Skills retrieved successfully"}

@app.post("/api/users/me/skills")
async def add_current_user_skill(
    name: str = Form(...),
    level: str = Form(...),
    category: str = Form(...),
    current_user: Dict[str, Any] = Depends(get_current_user_dep),
):
    if not name or not level or not category:
        raise HTTPException(status_code=400, detail="All fields are required")
    allowed_levels = {"Beginner", "Intermediate", "Advanced", "Expert"}
    allowed_categories = {"Technical", "Soft Skills", "Languages", "Industry-Specific"}
    if level not in allowed_levels:
        raise HTTPException(status_code=400, detail="Invalid proficiency level")
    if category not in allowed_categories:
        raise HTTPException(status_code=400, detail="Invalid skill category")
    name_clean = name.strip()
    if not name_clean:
        raise HTTPException(status_code=400, detail="Skill name is required")
    name_norm = name_clean.lower()
    dup = (
        supabase.table("skills")
        .select("id")
        .eq("user_id", current_user["id"])
        .eq("name_norm", name_norm)
        .limit(1)
        .execute()
    )
    if dup.data:
        raise HTTPException(status_code=409, detail="Duplicate skill not allowed")
    now = datetime.now(timezone.utc).isoformat()
    new_skill = {
        "user_id": current_user["id"],
        "name": name_clean,
        "level": level,
        "proficiency": level,
        "category": category,
        "order_index": 1_000_000,
        "created_at": now,
        "updated_at": now,
    }
    result = supabase.table("skills").insert(new_skill).execute()
    return {"success": True, "data": result.data[0] if result.data else None, "message": "Skill added successfully"}

@app.put("/api/users/me/skills/{skill_id}")
async def update_current_user_skill(
    skill_id: str,
    name: Optional[str] = Form(None),
    level: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    order_index: Optional[int] = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user_dep),
):
    if not skill_id or skill_id == "undefined":
        raise HTTPException(status_code=400, detail="Invalid skill ID")

    update_fields: Dict[str, Any] = {}

    if name is not None:
        name_clean = name.strip()
        if not name_clean:
            raise HTTPException(status_code=400, detail="Skill name cannot be empty")

        # Duplicate check against the generated column (OK to read, just don't write to it)
        name_norm = name_clean.lower()
        dup = (
            supabase.table("skills")
            .select("id")
            .eq("user_id", current_user["id"])
            .eq("name_norm", name_norm)        # ✅ query is fine
            .neq("id", skill_id)
            .limit(1)
            .execute()
        )
        if dup.data:
            raise HTTPException(status_code=409, detail="Duplicate skill not allowed")

        update_fields["name"] = name_clean       # ❌ don't set name_norm here

    if level is not None:
        allowed_levels = {"Beginner", "Intermediate", "Advanced", "Expert"}
        if level not in allowed_levels:
            raise HTTPException(status_code=400, detail="Invalid proficiency level")
        update_fields["level"] = level
        update_fields["proficiency"] = level

    if category is not None:
        allowed_categories = {"Technical", "Soft Skills", "Languages", "Industry-Specific"}
        if category not in allowed_categories:
            raise HTTPException(status_code=400, detail="Invalid skill category")
        update_fields["category"] = category

    if order_index is not None:
        try:
            update_fields["order_index"] = int(order_index)
        except Exception:
            raise HTTPException(status_code=400, detail="order_index must be an integer")

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()

    result = (
        supabase.table("skills")
        .update(update_fields)
        .eq("id", skill_id)
        .eq("user_id", current_user["id"])
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Skill not found or not owned by user")

    return {"success": True, "data": result.data[0], "message": "Skill updated successfully"}

@app.delete("/api/users/me/skills/{skill_id}")
async def delete_current_user_skill(skill_id: str, current_user: Dict[str, Any] = Depends(get_current_user_dep)):
    result = (
        supabase.table("skills")
        .delete()
        .eq("id", skill_id)
        .eq("user_id", current_user["id"])
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Skill not found or already deleted")
    return {"success": True, "data": None, "message": "Skill deleted successfully"}

@app.put("/api/users/me/skills/reorder")
async def reorder_skills(
    payload: ReorderPayload,
    current_user: Dict[str, Any] = Depends(get_current_user_dep),
):
    if not payload.items:
        raise HTTPException(status_code=400, detail="No items to reorder")
    now = datetime.now(timezone.utc).isoformat()
    updated = 0
    for item in payload.items:
        skill_id = str(item.id)
        res = (
            supabase.table("skills")
            .update({
                "category": item.category,
                "order_index": int(item.order_index),
                "updated_at": now,
            })
            .eq("id", skill_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if res.data:
            updated += 1
    return {"success": True, "count": updated, "message": "Order saved"}

# ---------------------------- Certification Endpoints ----------------------------
# ------------------------- Get User Certification ------------------------
@app.get("/api/users/me/certifications")
async def get_current_user_cert(current_user: Dict[str, Any] = Depends(get_current_user)):
    resp = (
        supabase.table("certifications")
        .select("*")
        .eq("user_id", current_user["id"])
        .order("does_not_expire", desc=True)
        .order("expiration_date", desc=True)
        .order("date_earned", desc=True)
        .execute()
    )
    out = []
    for r in resp.data or []:
        if isinstance(r.get("document_urls"), str):
            r["document_urls"] = [u.strip() for u in r["document_urls"].split(",") if u.strip()]
        out.append(r)
    return {"success": True, "data": out, "message": "Certifications retrieved successfully"}

# --------------------- Add User Certification ---------------------
@app.post("/api/users/me/certifications")
async def add_current_user_cert(
    name: str = Form(...),
    organization: str = Form(...),
    date_earned: str = Form(...),
    expiration_date: str | None = Form(None),
    does_not_expire: bool = Form(False),
    certification_number: str | None = Form(None),
    document_urls: str | None = Form(None),
    verification_status: str = Form("Pending"),
    category: str | None = Form(None),
    remind: bool = Form(False),
    remind_days_before: int | None = Form(30),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    if not name.strip() or not organization.strip() or not date_earned:
        raise HTTPException(status_code=400, detail="Missing required fields")

    try:
        earned = datetime.fromisoformat(date_earned.replace('Z', '+00:00')).date()
        exp = None
        if not does_not_expire and expiration_date:
            exp = datetime.fromisoformat(expiration_date.replace('Z', '+00:00')).date()
            if exp < earned:
                raise HTTPException(status_code=400, detail="Expiration date cannot be before date earned")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")

    row: Dict[str, Any] = {
        "user_id": current_user["id"],
        "name": name.strip(),
        "organization": organization.strip(),
        "date_earned": date_earned,
        "expiration_date": None if does_not_expire else (expiration_date or None),
        "does_not_expire": bool(does_not_expire),
        "certification_number": certification_number.strip() if certification_number and certification_number.strip() else None,
        "verification_status": verification_status if verification_status in ["Pending", "Verified", "Expired"] else "Pending",
        "category": category.strip() if category and category.strip() else None,
        "remind": bool(remind),
        "remind_days_before": (remind_days_before if remind else None),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    if document_urls and document_urls.strip():
        row["document_urls"] = [u.strip() for u in document_urls.split(",") if u.strip()]

    result = supabase.table("certifications").insert(row).execute()
    return {"success": True, "data": result.data[0], "message": "Certification added successfully"}

# --------------------- Update User Certification ---------------------
@app.put("/api/users/me/certifications/{certification_id}")
async def update_current_user_cert(
    certification_id: str,
    name: str = Form(None),
    organization: str = Form(None),
    date_earned: str = Form(None),
    expiration_date: str = Form(None),
    does_not_expire: bool = Form(None),
    certification_number: str = Form(None),
    document_urls: str = Form(None),
    verification_status: str = Form(None),
    category: str = Form(None),
    remind: bool = Form(None),
    remind_days_before: int = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    if not certification_id or certification_id == "undefined":
        raise HTTPException(status_code=400, detail="Invalid certification ID")

    update_fields: Dict[str, Any] = {}

    if name is not None:            update_fields["name"] = name.strip() or None
    if organization is not None:    update_fields["organization"] = organization.strip() or None
    if date_earned is not None:
        try:
            datetime.fromisoformat(date_earned.replace('Z', '+00:00')).date()
            update_fields["date_earned"] = date_earned
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_earned format")

    if does_not_expire is True:
        update_fields["does_not_expire"] = True
        update_fields["expiration_date"] = None
    elif does_not_expire is not None:
        update_fields["does_not_expire"] = False
        if expiration_date is not None:
            if expiration_date.strip():
                try:
                    exp = datetime.fromisoformat(expiration_date.replace('Z', '+00:00')).date()
                    if "date_earned" in update_fields:
                        start = datetime.fromisoformat(update_fields["date_earned"].replace('Z', '+00:00')).date()
                    else:
                        cur = supabase.table("certifications").select("date_earned").eq("id", certification_id).eq("user_id", current_user["id"]).limit(1).execute()
                        if not cur.data:
                            raise HTTPException(status_code=404, detail="Certification not found")
                        start = datetime.fromisoformat(cur.data[0]["date_earned"].replace('Z', '+00:00')).date()
                    if exp < start:
                        raise HTTPException(status_code=400, detail="Expiration date cannot be before date earned")
                    update_fields["expiration_date"] = expiration_date
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid expiration_date format")
            else:
                update_fields["expiration_date"] = None

    if certification_number is not None:
        update_fields["certification_number"] = certification_number.strip() or None

    if document_urls is not None:
        if document_urls.strip():
            update_fields["document_urls"] = [u.strip() for u in document_urls.split(",") if u.strip()]
        else:
            update_fields["document_urls"] = []

    if verification_status is not None:
        if verification_status in ["Pending", "Verified", "Expired"]:
            update_fields["verification_status"] = verification_status
        else:
            raise HTTPException(status_code=400, detail="Invalid verification_status")

    if category is not None:
        update_fields["category"] = category.strip() or None

    if remind is not None:
        update_fields["remind"] = bool(remind)
        update_fields["remind_days_before"] = (remind_days_before if remind else None)

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()

    result = (
        supabase.table("certifications")
        .update(update_fields)
        .eq("id", certification_id)
        .eq("user_id", current_user["id"])
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Certification not found")

    return {"success": True, "data": result.data[0], "message": "Certification updated successfully"}

# --------------------- Delete User Certification ---------------------
@app.delete("/api/users/me/certifications/{certification_id}")
async def delete_current_user_cert(certification_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    result = (
        supabase.table("certifications")
        .delete()
        .eq("id", certification_id)
        .eq("user_id", current_user["id"])
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Certification record not found or already deleted")
    return {"success": True, "data": None, "message": "Certification deleted successfully"}

# ---------------------------- Projects Endpoints ----------------------------
# ------------------------- Get User Project -------------------------
@app.get("/api/users/me/projects")
async def get_current_user_projects(current_user: Dict[str, Any] = Depends(get_current_user)):
    try:
        resp = supabase.table("projects").select("*").eq("user_id", current_user["id"]).order("created_at", desc=True).execute()
        
        return {
            "success": True,
            "data": resp.data,
            "message": "Projects retrieved successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve projects: {str(e)}")

# ------------------------- Add User Project -------------------------
@app.post("/api/users/me/projects")
async def add_current_user_project(
    project_name: str = Form(...),
    description: str = Form(...),
    role: str = Form(...),
    start_date: str = Form(...),
    end_date: str = Form(None),
    technologies: str = Form(None),
    project_url: str = Form(None),
    repository_url: str = Form(None),
    team_size: int = Form(None),
    collaboration_details: str = Form(None),
    outcomes: str = Form(None),
    achievements: str = Form(None),
    industry: str = Form(None),
    project_type: str = Form(None),
    status: str = Form("Completed"),
    media_urls: str = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    try:
        # Validate required fields
        if not project_name.strip():
            raise HTTPException(status_code=400, detail="Project name is required")
        if not description.strip():
            raise HTTPException(status_code=400, detail="Description is required")
        if not role.strip():
            raise HTTPException(status_code=400, detail="Role is required")
        
        # Validate dates
        try:
            start_date_obj = datetime.fromisoformat(start_date.replace('Z', '+00:00')).date()
            if end_date:
                end_date_obj = datetime.fromisoformat(end_date.replace('Z', '+00:00')).date()
                if end_date_obj < start_date_obj:
                    raise HTTPException(status_code=400, detail="End date cannot be before start date")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format")
        
        # Validate status
        valid_statuses = ["Completed", "Ongoing", "Planned"]
        if status not in valid_statuses:
            raise HTTPException(status_code=400, detail="Invalid status. Must be: Completed, Ongoing, or Planned")
        
        # Prepare project data
        project_data = {
            "user_id": current_user["id"],
            "project_name": project_name.strip(),
            "description": description.strip(),
            "role": role.strip(),
            "start_date": start_date,
            "end_date": end_date,
            "project_url": project_url.strip() if project_url and project_url.strip() else None,
            "repository_url": repository_url.strip() if repository_url and repository_url.strip() else None,
            "team_size": team_size,
            "collaboration_details": collaboration_details.strip() if collaboration_details and collaboration_details.strip() else None,
            "outcomes": outcomes.strip() if outcomes and outcomes.strip() else None,
            "achievements": achievements.strip() if achievements and achievements.strip() else None,
            "industry": industry.strip() if industry and industry.strip() else None,
            "project_type": project_type.strip() if project_type and project_type.strip() else None,
            "status": status,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Process technologies array
        if technologies and technologies.strip():
            tech_list = [tech.strip() for tech in technologies.split(',') if tech.strip()]
            project_data["technologies"] = tech_list
        
        # Process media URLs array
        if media_urls and media_urls.strip():
            media_list = [url.strip() for url in media_urls.split(',') if url.strip()]
            project_data["media_urls"] = media_list
        
        # Insert project
        resp = supabase.table("projects").insert(project_data).execute()
        
        if not resp.data:
            raise HTTPException(status_code=500, detail="Failed to create project")
        
        return {
            "success": True,
            "data": resp.data[0],
            "message": "Project added successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add project: {str(e)}")

# ------------------------- Update User Project -------------------------
@app.put("/api/users/me/projects/{project_id}")
async def update_current_user_project(
    project_id: str,
    project_name: str = Form(None),
    description: str = Form(None),
    role: str = Form(None),
    start_date: str = Form(None),
    end_date: str = Form(None),
    technologies: str = Form(None),
    project_url: str = Form(None),
    repository_url: str = Form(None),
    team_size: int = Form(None),
    collaboration_details: str = Form(None),
    outcomes: str = Form(None),
    achievements: str = Form(None),
    industry: str = Form(None),
    project_type: str = Form(None),
    status: str = Form(None),
    media_urls: str = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    try:
        # Verify project exists and belongs to user
        existing_resp = supabase.table("projects").select("*").eq("id", project_id).eq("user_id", current_user["id"]).execute()
        if not existing_resp.data:
            raise HTTPException(status_code=404, detail="Project not found")
        
        update_data = {}
        
        # Validate and add fields that are provided
        if project_name is not None:
            if not project_name.strip():
                raise HTTPException(status_code=400, detail="Project name cannot be empty")
            update_data["project_name"] = project_name.strip()
            
        if description is not None:
            if not description.strip():
                raise HTTPException(status_code=400, detail="Description cannot be empty")
            update_data["description"] = description.strip()
            
        if role is not None:
            if not role.strip():
                raise HTTPException(status_code=400, detail="Role cannot be empty")
            update_data["role"] = role.strip()
        
        # Date validation
        if start_date is not None:
            try:
                start_date_obj = datetime.fromisoformat(start_date.replace('Z', '+00:00')).date()
                update_data["start_date"] = start_date
                
                # If updating start date and end date exists, validate
                if existing_resp.data[0].get("end_date"):
                    existing_end = datetime.fromisoformat(existing_resp.data[0]["end_date"].replace('Z', '+00:00')).date()
                    if existing_end < start_date_obj:
                        raise HTTPException(status_code=400, detail="End date cannot be before start date")
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid start date format")
        
        if end_date is not None:
            try:
                end_date_obj = datetime.fromisoformat(end_date.replace('Z', '+00:00')).date()
                current_start = existing_resp.data[0].get("start_date")
                if current_start:
                    start_date_obj = datetime.fromisoformat(current_start.replace('Z', '+00:00')).date()
                    if end_date_obj < start_date_obj:
                        raise HTTPException(status_code=400, detail="End date cannot be before start date")
                update_data["end_date"] = end_date
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid end date format")
        
        # Optional fields
        if project_url is not None:
            update_data["project_url"] = project_url.strip() if project_url.strip() else None
            
        if repository_url is not None:
            update_data["repository_url"] = repository_url.strip() if repository_url.strip() else None
            
        if team_size is not None:
            update_data["team_size"] = team_size
            
        if collaboration_details is not None:
            update_data["collaboration_details"] = collaboration_details.strip() if collaboration_details.strip() else None
            
        if outcomes is not None:
            update_data["outcomes"] = outcomes.strip() if outcomes.strip() else None
            
        if achievements is not None:
            update_data["achievements"] = achievements.strip() if achievements.strip() else None
            
        if industry is not None:
            update_data["industry"] = industry.strip() if industry.strip() else None
            
        if project_type is not None:
            update_data["project_type"] = project_type.strip() if project_type.strip() else None
        
        # Status validation
        if status is not None:
            valid_statuses = ["Completed", "Ongoing", "Planned"]
            if status not in valid_statuses:
                raise HTTPException(status_code=400, detail="Invalid status. Must be: Completed, Ongoing, or Planned")
            update_data["status"] = status
        
        # Process arrays
        if technologies is not None:
            if technologies.strip():
                tech_list = [tech.strip() for tech in technologies.split(',') if tech.strip()]
                update_data["technologies"] = tech_list
            else:
                update_data["technologies"] = []
                
        if media_urls is not None:
            if media_urls.strip():
                media_list = [url.strip() for url in media_urls.split(',') if url.strip()]
                update_data["media_urls"] = media_list
            else:
                update_data["media_urls"] = []
        
        if not update_data:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        # Update project
        resp = supabase.table("projects").update(update_data).eq("id", project_id).eq("user_id", current_user["id"]).execute()
        
        if not resp.data:
            raise HTTPException(status_code=404, detail="Project not found after update")
        
        return {
            "success": True,
            "data": resp.data[0],
            "message": "Project updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update project: {str(e)}")

# ------------------------- Delete User Project -------------------------
@app.delete("/api/users/me/projects/{project_id}")
async def delete_current_user_project(
    project_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    try:
        # Verify project exists and belongs to user
        existing_resp = supabase.table("projects").select("id").eq("id", project_id).eq("user_id", current_user["id"]).execute()
        if not existing_resp.data:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Delete project
        supabase.table("projects").delete().eq("id", project_id).eq("user_id", current_user["id"]).execute()
        
        return {
            "success": True,
            "message": "Project deleted successfully",
            "data": None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete project: {str(e)}")

# ------------------ Admin: View All Profiles ------------------
@app.get("/api/admin/users")
async def admin_get_all_users(current_user: Dict[str, Any] = Depends(get_current_user)):
    # Allow only admins
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: admin access required")

    # Query all users (basic fields only)
    resp = supabase.table("users").select("id, email, first_name, last_name, role, created_at, updated_at").execute()

    return {
        "success": True,
        "count": len(resp.data),
        "data": resp.data,
        "message": "All user profiles retrieved successfully",
    }

# ---------------------------- Job Prospects Endpoints ----------------------------

@app.get("/api/users/me/deadlines")
async def get_user_deadlines(
    include_overdue: bool = Query(False),
    limit: Optional[int] = Query(None, ge=1, le=50),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Return this user's jobs with computed days_remaining + urgency color."""
    today = date.today()

    # fetch jobs for user that have a deadline (table name assumed 'jobs')
    # shape matches what your frontend already uses (application_deadline, job_title, company_name):contentReference[oaicite:7]{index=7}:contentReference[oaicite:8]{index=8}
    resp = (
        supabase.table("jobs")
        .select("*")
        .eq("user_id", current_user["id"])
        .not_.is_("application_deadline", None)   # deadline must exist
        .execute()
    )

    rows = resp.data or []
    items = []
    for j in rows:
        try:
            d = datetime.fromisoformat(j["application_deadline"]).date()
        except Exception:
            # allow YYYY-MM-DD strings too
            d = date.fromisoformat(str(j["application_deadline"])[:10])

        days_remaining = (d - today).days
        overdue = days_remaining < 0
        if overdue and not include_overdue:
            # keep but only if explicitly requested
            pass

        if days_remaining >= 14:
            color = "green"
        elif 7 <= days_remaining < 14:
            color = "yellow"
        elif 0 <= days_remaining < 7:
            color = "red"
        else:
            color = "gray"  # overdue

        items.append({
            "id": j["id"],
            "job_title": j.get("job_title"),
            "company_name": j.get("company_name"),
            "application_deadline": d.isoformat(),
            "days_remaining": days_remaining,
            "urgency": color,
            "overdue": overdue,
        })

    # order nearest first (overdue first if included, else soonest upcoming)
    items.sort(key=lambda x: (x["days_remaining"], x["application_deadline"]))
    if not include_overdue:
        items = [it for it in items if it["days_remaining"] >= 0]

    if limit:
        items = items[:limit]

    return {"success": True, "data": items, "message": "Deadlines computed"}
# --------------------------- Get Job Prospects ---------------------------
@app.get("/api/users/me/jobs")
async def get_current_user_jobs(current_user: Dict[str, Any] = Depends(get_current_user)):
    resp = (
        supabase.table("job_entries")
        .select("""
            id,
            job_title,
            company_name,
            location,
            salary_min,
            salary_max,
            job_url,
            application_deadline,
            job_description,
            industry,
            job_type,
            contact_name,
            contact_email,
            contact_phone,
            contact_role,
            salary_notes,
            interview_notes,
            status,
            order_index,
            created_at,
            updated_at
        """)
        .eq("user_id", current_user["id"])
        .order("created_at", desc=True)
        .execute()
    )
    return {
        "success": True,
        "data": resp.data,
        "message": "Job entries retrieved successfully"
    }

# --------------------------- Add Job Prospect ---------------------------
@app.post("/api/users/me/jobs")
async def add_current_user_job(
    job_title: str = Form(...),
    company_name: str = Form(...),
    location: str = Form(None),
    salary_min: float | None = Form(None),
    salary_max: float | None = Form(None),
    job_url: str = Form(None),
    application_deadline: str = Form(None),
    job_description: str = Form(None),
    industry: str = Form(None),
    job_type: str = Form(None),
    contact_name: str = Form(None),
    contact_email: str = Form(None),
    contact_phone: str = Form(None),
    contact_role: str = Form(None),
    salary_notes: str = Form(None),
    interview_notes: str = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    try:
        if not job_title.strip() or not company_name.strip():
            raise HTTPException(status_code=400, detail="Job title and company name are required")

        if job_description and len(job_description) > 2000:
            raise HTTPException(status_code=400, detail="Job description cannot exceed 2000 characters")

        if application_deadline:
            try:
                datetime.fromisoformat(application_deadline.replace("Z", "+00:00"))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid application_deadline format (use YYYY-MM-DD)")

        # ✅ Ensure min ≤ max
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            raise HTTPException(status_code=400, detail="Minimum salary cannot exceed maximum salary")

        job_data = {
            "user_id": current_user["id"],
            "job_title": job_title.strip(),
            "company_name": company_name.strip(),
            "location": location.strip() if location else None,
            "salary_min": salary_min,
            "salary_max": salary_max,
            "job_url": job_url.strip() if job_url else None,
            "application_deadline": application_deadline,
            "job_description": job_description.strip() if job_description else None,
            "industry": industry.strip() if industry else None,
            "job_type": job_type.strip() if job_type else None,
            "contact_name": contact_name.strip() if contact_name else None,
            "contact_email": contact_email.strip() if contact_email else None,
            "contact_phone": contact_phone.strip() if contact_phone else None,
            "contact_role": contact_role.strip() if contact_role else None,
            "salary_notes": salary_notes.strip() if salary_notes else None,
            "interview_notes": interview_notes.strip() if interview_notes else None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        result = supabase.table("job_entries").insert(job_data).execute()
        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to create job entry")

        return {"success": True, "data": result.data[0], "message": "Job entry added successfully"}

    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] add_current_user_job: {e}")
        raise HTTPException(status_code=500, detail="Error saving job entry")

# --------------------------- Edit Job Prospect ---------------------------
# --------------------------- Edit Job Prospect ---------------------------
@app.put("/api/users/me/jobs/{job_id}")
async def update_current_user_job(
    job_id: str,
    job_title: str = Form(None),
    company_name: str = Form(None),
    location: str = Form(None),
    salary_min: str = Form(None),  # Accept as string to handle empty values
    salary_max: str = Form(None),  # Accept as string to handle empty values
    job_url: str = Form(None),
    application_deadline: str = Form(None),
    job_description: str = Form(None),
    industry: str = Form(None),
    job_type: str = Form(None),
    contact_name: str = Form(None),
    contact_email: str = Form(None),
    contact_phone: str = Form(None),
    contact_role: str = Form(None),
    salary_notes: str = Form(None),
    interview_notes: str = Form(None),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    try:
        if not job_id or job_id == "undefined":
            raise HTTPException(status_code=400, detail="Invalid job ID")

        if job_description and len(job_description) > 2000:
            raise HTTPException(status_code=400, detail="Job description cannot exceed 2000 characters")

        if application_deadline:
            try:
                datetime.fromisoformat(application_deadline.replace("Z", "+00:00"))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid application_deadline format")

        # Handle salary_min and salary_max conversion
        salary_min_val = None
        salary_max_val = None
        
        if salary_min is not None and salary_min.strip() != "":
            try:
                salary_min_val = float(salary_min)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid salary_min value")
        
        if salary_max is not None and salary_max.strip() != "":
            try:
                salary_max_val = float(salary_max)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid salary_max value")

        # Validate salary range
        if salary_min_val is not None and salary_max_val is not None and salary_min_val > salary_max_val:
            raise HTTPException(status_code=400, detail="Minimum salary cannot exceed maximum salary")

        update_fields: Dict[str, Any] = {}
        if job_title is not None:        
            update_fields["job_title"] = job_title.strip()
        if company_name is not None:     
            update_fields["company_name"] = company_name.strip()
        if location is not None:         
            update_fields["location"] = location.strip() or None
        if salary_min is not None:  # Always update, even if setting to None
            update_fields["salary_min"] = salary_min_val
        if salary_max is not None:  # Always update, even if setting to None  
            update_fields["salary_max"] = salary_max_val
        if job_url is not None:          
            update_fields["job_url"] = job_url.strip() or None
        if application_deadline is not None: 
            update_fields["application_deadline"] = application_deadline or None
        if job_description is not None:  
            update_fields["job_description"] = (job_description or "").strip()[:2000] or None
        if industry is not None:         
            update_fields["industry"] = industry.strip() or None
        if job_type is not None:         
            update_fields["job_type"] = job_type.strip() or None
        if contact_name is not None:     
            update_fields["contact_name"] = contact_name.strip() or None
        if contact_email is not None:    
            update_fields["contact_email"] = contact_email.strip() or None
        if contact_phone is not None:    
            update_fields["contact_phone"] = contact_phone.strip() or None
        if contact_role is not None:     
            update_fields["contact_role"] = contact_role.strip() or None
        if salary_notes is not None:     
            update_fields["salary_notes"] = salary_notes.strip() or None
        if interview_notes is not None:  
            update_fields["interview_notes"] = interview_notes.strip() or None

        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields to update")

        update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()

        result = (
            supabase.table("job_entries")
            .update(update_fields)
            .eq("id", job_id)
            .eq("user_id", current_user["id"])
            .execute()
        )

        if not result.data:
            raise HTTPException(status_code=404, detail="Job not found or not owned by user")

        return {"success": True, "data": result.data[0], "message": "Job updated successfully"}

    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] update_current_user_job: {e}")
        raise HTTPException(status_code=500, detail="Error updating job entry")
    
# --------------------------- Delete Job Prospect ---------------------------
@app.delete("/api/users/me/jobs/{job_id}")
async def delete_current_user_job(
    job_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    try:
        if not job_id or job_id == "undefined":
            raise HTTPException(status_code=400, detail="Invalid job ID")

        result = (
            supabase.table("job_entries")
            .delete()
            .eq("id", job_id)
            .eq("user_id", current_user["id"])
            .execute()
        )

        if not result.data:
            raise HTTPException(status_code=404, detail="Job not found or already deleted")

        return {
            "success": True,
            "data": None,
            "message": "Job deleted successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] delete_current_user_job: {e}")
        raise HTTPException(status_code=500, detail="Error deleting job entry")

# --------------------------- Update Job Stage ---------------------------
class JobUpdate(BaseModel):
    status: Optional[str] = None
    order_index: Optional[int] = None

@app.put("/api/users/me/jobs/{job_id}/reorder")
async def reorder_current_user_job(
    job_id: str,
    job_update: JobUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    if not job_id or job_id == "undefined":
        raise HTTPException(status_code=400, detail="Invalid job ID")

    update_fields = {}

    if job_update.status is not None:
        allowed_statuses = ["Interested", "Applied", "Phone Screen", "Interview", "Offer", "Rejected"]
        if job_update.status not in allowed_statuses:
            raise HTTPException(status_code=400, detail="Invalid job status")
        update_fields["status"] = job_update.status
        update_fields["status_changed_at"] = datetime.now(timezone.utc).isoformat()

    if job_update.order_index is not None:
        try:
            update_fields["order_index"] = int(job_update.order_index)
        except Exception:
            raise HTTPException(status_code=400, detail="order_index must be an integer")

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()

    result = (
        supabase.table("job_entries")
        .update(update_fields)
        .eq("id", job_id)
        .eq("user_id", current_user["id"])
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Job not found or not owned by user")

    return {"success": True, "data": result.data[0], "message": "Job updated successfully"}