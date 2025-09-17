from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mail import Mail, Message
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta
import random, string 

from config import Config

from sqlalchemy import create_engine, Column, Integer, String, Boolean, ForeignKey, TIMESTAMP
from sqlalchemy.orm import sessionmaker, declarative_base, relationship, scoped_session

app = Flask(__name__)
app.config.from_object(Config)

# Session config
app.permanent_session_lifetime = timedelta(hours=4)

# DB setup
engine = create_engine(app.config["SQLALCHEMY_DATABASE_URI"], pool_pre_ping=True)
SessionLocal = scoped_session(sessionmaker(bind=engine, autoflush=False, autocommit=False))
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    otp = Column(String(10))
    is_verified = Column(Boolean, default=False)
    has_voted = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    votes = relationship("Vote", back_populates="user")

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    party = Column(String(100))
    vote_count = Column(Integer, default=0)

    votes = relationship("Vote", back_populates="candidate")

class Vote(Base):
    __tablename__ = "votes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    vote_time = Column(TIMESTAMP, server_default=func.now())

    user = relationship("User", back_populates="votes")
    candidate = relationship("Candidate", back_populates="votes")

Base.metadata.create_all(engine)

# Mail setup
mail = Mail(app)

def generate_otp(length=6):
    return ''.join(random.choices(string.digits, k=length))

def send_otp_email(to_email, otp):
    try:
        msg = Message("Your OTP for Online Voting", recipients=[to_email])
        msg.body = f"Your OTP is: {otp}. It is valid for 10 minutes."
        mail.send(msg)
        app.logger.info(f"OTP sent to {to_email}")
        return True
    except Exception as e:
        # Fallback: log OTP to console for dev if email fails (useful without SMTP configured)
        app.logger.warning(f"Could not send email: {e}. Fallback to console.")
        print(f"[DEV ONLY OTP for {to_email}] -> {otp}")
        return False

def login_required(view):
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    wrapper.__name__ = view.__name__
    return wrapper

def admin_required(view):
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Admin login required.", "warning")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    wrapper.__name__ = view.__name__
    return wrapper

@app.route('/')
def index():
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).order_by(Candidate.name).all()
        total_votes = db.query(func.sum(Candidate.vote_count)).scalar() or 0
        return render_template('index.html', candidates=candidates, total_votes=total_votes)
    finally:
        db.close()

# ---------------- User Auth ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        if not name or not email or not password:
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))
        db = SessionLocal()
        try:
            user = User(name=name, email=email, password_hash=generate_password_hash(password))
            user.otp = generate_otp()
            db.add(user)
            db.commit()
            send_otp_email(email, user.otp)
            session['pending_email'] = email
            flash('Registered successfully. Enter OTP sent to your email.', 'success')
            return redirect(url_for('verify_otp'))
        except IntegrityError:
            db.rollback()
            flash('Email already registered.', 'danger')
        finally:
            db.close()
    return render_template('register.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    email = session.get('pending_email')
    if not email:
        flash('No pending verification. Please register first.', 'warning')
        return redirect(url_for('register'))
    if request.method == 'POST':
        otp = request.form.get('otp', '').strip()
        db = SessionLocal()
        try:
            user = db.query(User).filter_by(email=email).first()
            if user and user.otp == otp:
                user.is_verified = True
                user.otp = None
                db.commit()
                flash('Email verified! You can now log in.', 'success')
                session.pop('pending_email', None)
                return redirect(url_for('login'))
            else:
                flash('Invalid OTP.', 'danger')
        finally:
            db.close()
    return render_template('verify_otp.html', email=email)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        db = SessionLocal()
        try:
            user = db.query(User).filter_by(email=email).first()
            if user and check_password_hash(user.password_hash, password):
                if not user.is_verified:
                    flash('Please verify your email first.', 'warning')
                    session['pending_email'] = email
                    return redirect(url_for('verify_otp'))
                session['user_id'] = user.id
                session['user_name'] = user.name
                flash('Welcome back!', 'success')
                return redirect(url_for('vote'))
            else:
                flash('Invalid credentials.', 'danger')
        finally:
            db.close()
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out.', 'info')
    return redirect(url_for('index'))

# ---------------- Voting ----------------
@app.route('/vote', methods=['GET', 'POST'])
@login_required
def vote():
    db = SessionLocal()
    try:
        user = db.query(User).get(session['user_id'])
        if user.has_voted:
            flash('You have already cast your vote.', 'info')
            return redirect(url_for('success'))
        if request.method == 'POST':
            candidate_id = request.form.get('candidate_id')
            if not candidate_id:
                flash('Please select a candidate.', 'warning')
                return redirect(url_for('vote'))
            candidate = db.query(Candidate).get(int(candidate_id))
            if not candidate:
                flash('Candidate not found.', 'danger')
                return redirect(url_for('vote'))
            # mark vote
            from sqlalchemy import text
            vote = Vote(user_id=user.id, candidate_id=candidate.id)
            user.has_voted = True
            candidate.vote_count = (candidate.vote_count or 0) + 1
            db.add(vote)
            db.commit()
            flash('Vote submitted successfully!', 'success')
            return redirect(url_for('success'))
        candidates = db.query(Candidate).order_by(Candidate.name).all()
        return render_template('vote.html', candidates=candidates)
    finally:
        db.close()

@app.route('/success')
@login_required
def success():
    return render_template('success.html')

# --------------- Admin -------------------
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        if email == app.config['ADMIN_EMAIL'] and password == app.config['ADMIN_PASSWORD']:
            session['is_admin'] = True
            flash('Admin logged in.', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid admin credentials.', 'danger')
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('is_admin', None)
    flash('Admin logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).order_by(Candidate.vote_count.desc()).all()
        voters = db.query(User).order_by(User.created_at.desc()).limit(10).all()
        total_users = db.query(User).count()
        total_votes = db.query(func.sum(Candidate.vote_count)).scalar() or 0
        return render_template('admin_dashboard.html',
                               candidates=candidates,
                               voters=voters,
                               total_users=total_users,
                               total_votes=total_votes)
    finally:
        db.close()

@app.route('/admin/candidates', methods=['GET', 'POST'])
@admin_required
def admin_candidates():
    db = SessionLocal()
    try:
        if request.method == 'POST':
            action = request.form.get('action')
            if action == 'add':
                name = request.form.get('name', '').strip()
                party = request.form.get('party', '').strip()
                if not name:
                    flash('Candidate name is required.', 'danger')
                else:
                    db.add(Candidate(name=name, party=party or None))
                    db.commit()
                    flash('Candidate added.', 'success')
            elif action == 'delete':
                cid = int(request.form.get('candidate_id'))
                c = db.query(Candidate).get(cid)
                if c:
                    db.delete(c)
                    db.commit()
                    flash('Candidate deleted.', 'info')
        candidates = db.query(Candidate).order_by(Candidate.name).all()
        return render_template('admin_candidates.html', candidates=candidates)
    finally:
        db.close()

# API for live results (optional)
@app.route('/api/results')
def api_results():
    db = SessionLocal()
    try:
        rows = db.query(Candidate).order_by(Candidate.vote_count.desc()).all()
        data = [{"id": c.id, "name": c.name, "party": c.party, "votes": c.vote_count or 0} for c in rows]
        return jsonify(data)
    finally:
        db.close()

if __name__ == '__main__':
    app.run(debug=True)            





    
