# 🛡 Secure File Vault 2025

A futuristic, encrypted file storage application with a 2025 cyberpunk aesthetic. Built with Flask, featuring user authentication, file encryption/decryption, and a sleek UI.

## Features

- 🔐 **User Authentication**: Secure login and registration system
- 👤 **User Profiles**: Edit your name and email
- 📁 **File Encryption**: All uploaded files are encrypted using Fernet cryptography
- 💾 **Secure Storage**: Files are stored encrypted on the server
- 🎨 **2025 Design**: Futuristic UI with neon colors, animations, and cyberpunk styling
- 📱 **Responsive**: Works on desktop and mobile devices

## Tech Stack

- **Backend**: Flask (Python)
- **Database**: SQLite
- **Authentication**: Flask-Login
- **Encryption**: Cryptography (Fernet)
- **Password Hashing**: bcrypt
- **Frontend**: HTML, CSS (Orbitron font)

## Installation

1. **Clone or download** the project files

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python app.py
   ```

4. **Open your browser** and go to `http://127.0.0.1:5000`

## Usage

1. **Register**: Create a new account with your name, email, and password
2. **Login**: Sign in with your credentials
3. **Upload Files**: Use the dashboard to upload files (they'll be encrypted automatically)
4. **Download Files**: Click download to get your decrypted files
5. **Edit Profile**: Click "Profile" to update your information
6. **Logout**: Securely sign out of your account

## Security Features

- **Password Hashing**: Uses bcrypt for secure password storage
- **File Encryption**: All files are encrypted with Fernet symmetric encryption
- **Session Management**: Secure user sessions with Flask-Login
- **CSRF Protection**: Built-in Flask security features

## Project Structure

```
securefilevault/
├── app.py                 # Main Flask application
├── database.db           # SQLite database (created automatically)
├── requirements.txt      # Python dependencies
├── templates/            # HTML templates
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   └── profile.html
├── static/
│   └── style.css         # 2025 Cyberpunk styling
└── uploads/              # Encrypted file storage
```

## Development

The application uses:
- SQLite for data persistence
- Fernet encryption for file security
- Flask-Login for user management
- Responsive CSS with modern animations

## Future Enhancements

- File sharing between users
- Two-factor authentication
- File versioning
- Admin panel
- API endpoints

---

**Note**: This is a development server. For production use, deploy with a WSGI server like Gunicorn and use environment variables for secrets.