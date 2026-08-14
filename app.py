import os
import io
import mimetypes
import bcrypt
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from flask_login import LoginManager, login_user, login_required, logout_user, UserMixin, current_user
from pymongo import MongoClient
from bson.objectid import ObjectId
from cryptography.fernet import Fernet, InvalidToken

# ================== INITIALIZATION ==================
app = Flask(__name__)
app.secret_key = "secretkey_for_session" 

UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ================== ENCRYPTION SETUP ==================
ENCRYPTION_KEY = b'ur3g57IIO-XhY8zQEPEvRUJ80AJmoFqz5XZHZBRdBhM='
cipher = Fernet(ENCRYPTION_KEY)

# ================== MONGODB SETUP ==================
client = MongoClient("mongodb://localhost:27017/")
db = client["secure_vault"]
users_collection = db["users"]
files_collection = db["files"]

# ================== LOGIN MANAGER ==================
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

class User(UserMixin):
    def __init__(self, id, email, name):
        self.id = id
        self.email = email
        self.name = name

@login_manager.user_loader
def load_user(user_id):
    user = users_collection.find_one({"_id": ObjectId(user_id)})
    if user:
        return User(str(user["_id"]), user["email"], user.get("name", ""))
    return None

# ================== ROUTES ==================

@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        name = request.form['name']
        if users_collection.find_one({"email": email}):
            flash("Email already exists!")
            return redirect(url_for('register'))
        hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        users_collection.insert_one({
            "email": email,
            "password": hashed_pw.decode('utf-8'),
            "name": name
        })
        flash("Registered successfully!")
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = users_collection.find_one({"email": email})
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
            user_obj = User(str(user['_id']), user['email'], user.get('name', ''))
            login_user(user_obj)
            return redirect(url_for('dashboard'))
        flash("Invalid login credentials")
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ---------- DASHBOARD (SMART FAVORITES LOGIC) ----------
@app.route('/dashboard')
@login_required
def dashboard():
    # 1. Get arguments from the URL
    view = request.args.get('view', 'all')
    search_query = request.args.get('search', '').strip()
    
    # 2. Base Query: Always filter by the current logged-in user
    query = {"user_id": current_user.id}
    
    # 3. Apply View Filters
    if view == 'trash':
        query["is_deleted"] = True
    elif view == 'recent':
        # Files from the last 7 days
        seven_days_ago = datetime.now() - timedelta(days=7)
        query["uploaded_at"] = {"$gte": seven_days_ago}
        query["is_deleted"] = {"$ne": True}
    elif view == 'favorites':
        # Smart Favorites: Files with 5+ views
        query["view_count"] = {"$gte": 5}
        query["is_deleted"] = {"$ne": True}
    else:
        # Default 'all' view
        query["is_deleted"] = {"$ne": True}

    # 4. Apply Search Logic
    if search_query:
        query["filename"] = {"$regex": search_query, "$options": "i"}

    # 5. Determine Sorting
    # Favorites are sorted by popularity, others by newest upload
    sort_field = "view_count" if view == 'favorites' else "uploaded_at"
    
    # Use your defined collection (e.g., db.files or files_collection)
    files = list(db.files.find(query).sort(sort_field, -1))
    
    # 6. Calculate total size for the Storage Bar
    total_size = sum(f.get('size', 0) for f in files)
    
    return render_template('dashboard.html', 
                           files=files, 
                           total_size=total_size, 
                           current_view=view)

# ---------- FILE OPERATIONS ----------
@app.route('/upload', methods=['POST'])
@login_required
def upload():
    if 'file' not in request.files:
        flash("No file part")
        return redirect(url_for('dashboard'))
    file = request.files['file']
    if file.filename == '':
        flash("No selected file")
        return redirect(url_for('dashboard'))

    filename = file.filename
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    data = file.read()
    file_size = len(data)
    encrypted = cipher.encrypt(data)

    with open(filepath, 'wb') as f:
        f.write(encrypted)

    files_collection.insert_one({
        "filename": filename,
        "user_id": current_user.id,
        "uploaded_at": datetime.now(),
        "size": file_size,
        "is_deleted": False,
        "view_count": 0  # Start with 0 views
    })
    flash("File uploaded and encrypted!")
    return redirect(url_for('dashboard'))

@app.route('/download/<filename>')
@login_required
def download(filename):
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(file_path):
        return "File not found.", 404
    
    # Increment view_count for "Smart Favorites"
    files_collection.update_one(
        {"filename": filename, "user_id": current_user.id},
        {"$inc": {"view_count": 1}}
    )
    
    with open(file_path, 'rb') as f:
        encrypted_data = f.read()
    try:
        decrypted_data = cipher.decrypt(encrypted_data)
        mime_type, _ = mimetypes.guess_type(filename)
        return send_file(
            io.BytesIO(decrypted_data),
            mimetype=mime_type or 'application/octet-stream',
            as_attachment=False,
            download_name=filename
        )
    except InvalidToken:
        return "Invalid Encryption Key.", 403

# ---------- TRASH & PROFILE ----------
@app.route('/delete/<filename>')
@login_required
def delete_file(filename):
    files_collection.update_one(
        {"filename": filename, "user_id": current_user.id},
        {"$set": {"is_deleted": True}}
    )
    flash("Moved to trash.")
    return redirect(url_for('dashboard'))

@app.route('/restore/<filename>')
@login_required
def restore_file(filename):
    files_collection.update_one(
        {"filename": filename, "user_id": current_user.id},
        {"$set": {"is_deleted": False}}
    )
    flash("File restored.")
    return redirect(url_for('dashboard', view='trash'))

@app.route('/permanent_delete/<filename>')
@login_required
def permanent_delete(filename):
    file_data = files_collection.find_one({"filename": filename, "user_id": current_user.id})
    if file_data:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        files_collection.delete_one({"_id": file_data["_id"]})
        flash("Permanently deleted.")
    return redirect(url_for('dashboard', view='trash'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        new_name = request.form.get('name')
        new_email = request.form.get('email')

        # Update user record in MongoDB
        users_collection.update_one(
            {"_id": ObjectId(current_user.id)},
            {"$set": {
                "name": new_name,
                "email": new_email
            }}
        )

        flash("Account details updated successfully!")
        return redirect(url_for('profile'))
    
    # Sync count with active dashboard
    files_count = files_collection.count_documents({
        "user_id": current_user.id, 
        "is_deleted": {"$ne": True}
    })
    
    return render_template('profile.html', files_count=files_count)

# --- NEW PORTAL HUB ROUTES ---

@app.route('/storage')
@login_required
def storage():
    files = list(files_collection.find({"user_id": current_user.id, "is_deleted": {"$ne": True}}))
    
    # Use .get('size', 0) here too! This prevents the 'dict object has no attribute size' error in Python
    total_bytes = sum(f.get('size', 0) for f in files)
    
    total_mb = round(total_bytes / (1024 * 1024), 2)
    limit_mb = 5120
    percent_used = min(round((total_mb / limit_mb) * 100), 100)

    return render_template('storage.html', 
                           files=files, 
                           total_mb=total_mb, 
                           percent_used=percent_used)

@app.route('/security')
@login_required
def security():
    return "<h1>Security Center</h1><p>Coming Soon!</p><a href='/dashboard'>Back</a>"

@app.route('/activity')
@login_required
def activity():
    return "<h1>Activity Log</h1><p>Coming Soon!</p><a href='/dashboard'>Back</a>"


if __name__ == '__main__':
    # Changed use_reloader to True so it detects your new routes automatically
    app.run(host='127.0.0.1', port=5000, debug=True, use_reloader=True)