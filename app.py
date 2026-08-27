from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin, current_user
from werkzeug.utils import secure_filename
from xhtml2pdf import pisa
from io import BytesIO
import os
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image

# ------------------ App Setup ------------------
app = Flask(__name__)
app.secret_key = 'Janu@2005'

# ------------------ Config ------------------
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ------------------ Extensions ------------------
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ------------------ Models ------------------
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(200))

class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    filename = db.Column(db.String(100))
    result = db.Column(db.String(50))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ------------------ Routes ------------------
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and bcrypt.check_password_hash(user.password, request.form['password']):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials, please enter the correct details or register.')
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        hashed_pw = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')
        user = User(
            username=request.form['username'],
            password=hashed_pw
        )
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    if request.method == 'POST':
        file = request.files['fingerprint']
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Load and predict
        model = load_model('model/cnn_model.h5')
        img = image.load_img(filepath, target_size=(128, 128), color_mode='grayscale')
        img_array = image.img_to_array(img)
        img_array = np.expand_dims(img_array, axis=0) / 255.0
        prediction = model.predict(img_array)
        blood_groups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
        result = blood_groups[np.argmax(prediction)]

        # Save to session and database
        session['result'] = result
        pred = Prediction(user_id=current_user.id, filename=filename, result=result)
        db.session.add(pred)
        db.session.commit()

        return render_template('result.html', result=result, image=filename)

    return render_template('dashboard.html')

@app.route('/admin')
@login_required
def admin():
    predictions = Prediction.query.all()
    blood_group_stats = {}

    for pred in predictions:
        if pred.result in blood_group_stats:
            blood_group_stats[pred.result] += 1
        else:
            blood_group_stats[pred.result] = 1

    return render_template('admin.html', predictions=predictions, stats=blood_group_stats)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/download_report')
@login_required
def download_report():
    result = session.get('result')
    if not result:
        result = "Not predicted yet"

    username = current_user.username
    prediction = Prediction.query.filter_by(user_id=current_user.id).order_by(Prediction.id.desc()).first()

    if not prediction:
        return 'No prediction found.'

    fingerprint_path = os.path.join(app.config['UPLOAD_FOLDER'], prediction.filename)

    import base64
    with open(fingerprint_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        fingerprint_image = f"data:image/png;base64,{encoded_string}"

    # Render the updated stylish PDF template
    html = render_template(
        'report_template.html',
        result=prediction.result,
        user=username,
        fingerprint=fingerprint_image
    )

    pdf = BytesIO()
    pisa_status = pisa.CreatePDF(html, dest=pdf)

    if not pisa_status.err:
        pdf.seek(0)
        return send_file(pdf, as_attachment=True, download_name='blood_group_report.pdf')
    return 'PDF generation failed', 500

# ------------------ Main ------------------
if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    with app.app_context():
        db.create_all()
    app.run(debug=True)