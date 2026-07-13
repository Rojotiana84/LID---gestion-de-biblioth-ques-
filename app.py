from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import os

# Ataovy azo antoka fa tsara ny path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')

app = Flask(__name__, template_folder=TEMPLATE_DIR)
app.secret_key = 'ma_cle_secrete_123456789'

# Configuration de la base de données
DB_PATH = os.path.join(BASE_DIR, 'instance', 'bibliotheque.db')
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_PATH}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ============ MODELES ============
class Utilisateur(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    mot_de_passe = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='utilisateur')

class Livre(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(200), nullable=False)
    auteur = db.Column(db.String(100), nullable=False)
    isbn = db.Column(db.String(20), unique=True)
    annee_publication = db.Column(db.Integer)
    quantite = db.Column(db.Integer, default=1)
    quantite_disponible = db.Column(db.Integer, default=1)

class Membre(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    telephone = db.Column(db.String(20))
    adresse = db.Column(db.Text)
    actif = db.Column(db.Boolean, default=True)

class Emprunt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    livre_id = db.Column(db.Integer, db.ForeignKey('livre.id'), nullable=False)
    membre_id = db.Column(db.Integer, db.ForeignKey('membre.id'), nullable=False)
    date_emprunt = db.Column(db.DateTime, default=datetime.utcnow)
    date_retour_prevue = db.Column(db.DateTime, nullable=False)
    date_retour_effective = db.Column(db.DateTime)
    statut = db.Column(db.String(20), default='en_cours')

# ============ ROUTES ============

# Route principale
@app.route('/')
def index():
    if 'utilisateur_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

# Routes d'authentification
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        mot_de_passe = request.form.get('mot_de_passe')
        
        utilisateur = Utilisateur.query.filter_by(email=email).first()
        
        if utilisateur and check_password_hash(utilisateur.mot_de_passe, mot_de_passe):
            session['utilisateur_id'] = utilisateur.id
            session['utilisateur_nom'] = utilisateur.nom
            session['role'] = utilisateur.role
            flash('Connexion réussie !', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Email ou mot de passe incorrect', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Vous avez été déconnecté', 'info')
    return redirect(url_for('login'))

# Route Dashboard
@app.route('/dashboard')
def dashboard():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    total_livres = Livre.query.count()
    total_membres = Membre.query.count()
    emprunts_en_cours = Emprunt.query.filter_by(statut='en_cours').count()
    
    return render_template('dashboard.html', 
                         total_livres=total_livres,
                         total_membres=total_membres,
                         emprunts_en_cours=emprunts_en_cours)

# ============ ROUTES POUR LES LIVRES ============

@app.route('/livres')
def livres():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    livres = Livre.query.all()
    return render_template('livres.html', livres=livres)

@app.route('/ajouter_livre', methods=['GET', 'POST'])
def ajouter_livre():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        titre = request.form.get('titre')
        auteur = request.form.get('auteur')
        isbn = request.form.get('isbn')
        annee_publication = request.form.get('annee_publication', type=int)
        quantite = request.form.get('quantite', type=int, default=1)
        
        livre = Livre(
            titre=titre,
            auteur=auteur,
            isbn=isbn,
            annee_publication=annee_publication,
            quantite=quantite,
            quantite_disponible=quantite
        )
        
        db.session.add(livre)
        db.session.commit()
        flash('Livre ajouté avec succès !', 'success')
        return redirect(url_for('livres'))
    
    return render_template('ajouter_livre.html')

@app.route('/modifier_livre/<int:id>', methods=['GET', 'POST'])
def modifier_livre(id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    livre = Livre.query.get_or_404(id)
    
    if request.method == 'POST':
        livre.titre = request.form.get('titre')
        livre.auteur = request.form.get('auteur')
        livre.isbn = request.form.get('isbn')
        livre.annee_publication = request.form.get('annee_publication', type=int)
        nouvelle_quantite = request.form.get('quantite', type=int)
        
        if nouvelle_quantite:
            difference = nouvelle_quantite - livre.quantite
            livre.quantite = nouvelle_quantite
            livre.quantite_disponible += difference
        
        db.session.commit()
        flash('Livre modifié avec succès !', 'success')
        return redirect(url_for('livres'))
    
    return render_template('modifier_livre.html', livre=livre)

@app.route('/supprimer_livre/<int:id>')
def supprimer_livre(id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    livre = Livre.query.get_or_404(id)
    
    # Vérifier si le livre est emprunté
    emprunts_actifs = Emprunt.query.filter_by(livre_id=id, statut='en_cours').count()
    if emprunts_actifs > 0:
        flash('Impossible de supprimer ce livre car il est actuellement emprunté', 'danger')
    else:
        db.session.delete(livre)
        db.session.commit()
        flash('Livre supprimé avec succès !', 'success')
    
    return redirect(url_for('livres'))

# ============ ROUTES POUR LES MEMBRES ============

@app.route('/membres')
def membres():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    membres = Membre.query.all()
    return render_template('membres.html', membres=membres)

@app.route('/ajouter_membre', methods=['GET', 'POST'])
def ajouter_membre():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        nom = request.form.get('nom')
        prenom = request.form.get('prenom')
        email = request.form.get('email')
        telephone = request.form.get('telephone')
        adresse = request.form.get('adresse')
        
        membre = Membre(
            nom=nom,
            prenom=prenom,
            email=email,
            telephone=telephone,
            adresse=adresse
        )
        
        db.session.add(membre)
        db.session.commit()
        flash('Membre ajouté avec succès !', 'success')
        return redirect(url_for('membres'))
    
    return render_template('ajouter_membre.html')

@app.route('/modifier_membre/<int:id>', methods=['GET', 'POST'])
def modifier_membre(id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    membre = Membre.query.get_or_404(id)
    
    if request.method == 'POST':
        membre.nom = request.form.get('nom')
        membre.prenom = request.form.get('prenom')
        membre.email = request.form.get('email')
        membre.telephone = request.form.get('telephone')
        membre.adresse = request.form.get('adresse')
        
        db.session.commit()
        flash('Membre modifié avec succès !', 'success')
        return redirect(url_for('membres'))
    
    return render_template('modifier_membre.html', membre=membre)

@app.route('/supprimer_membre/<int:id>')
def supprimer_membre(id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    membre = Membre.query.get_or_404(id)
    
    # Vérifier si le membre a des emprunts en cours
    emprunts_actifs = Emprunt.query.filter_by(membre_id=id, statut='en_cours').count()
    if emprunts_actifs > 0:
        flash('Impossible de supprimer ce membre car il a des emprunts en cours', 'danger')
    else:
        db.session.delete(membre)
        db.session.commit()
        flash('Membre supprimé avec succès !', 'success')
    
    return redirect(url_for('membres'))

# ============ ROUTES POUR LES EMPRUNTS ============

@app.route('/emprunts')
def emprunts():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    emprunts = Emprunt.query.order_by(Emprunt.date_emprunt.desc()).all()
    livres = Livre.query.filter(Livre.quantite_disponible > 0).all()
    membres = Membre.query.filter_by(actif=True).all()
    
    return render_template('emprunts.html', 
                         emprunts=emprunts,
                         livres=livres,
                         membres=membres)

@app.route('/nouvel_emprunt', methods=['POST'])
def nouvel_emprunt():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    livre_id = request.form.get('livre_id')
    membre_id = request.form.get('membre_id')
    duree = request.form.get('duree', type=int, default=14)
    
    if not livre_id or not membre_id:
        flash('Veuillez sélectionner un livre et un membre', 'danger')
        return redirect(url_for('emprunts'))
    
    livre = Livre.query.get(livre_id)
    if not livre or livre.quantite_disponible < 1:
        flash('Ce livre n\'est pas disponible', 'danger')
        return redirect(url_for('emprunts'))
    
    emprunt = Emprunt(
        livre_id=livre_id,
        membre_id=membre_id,
        date_retour_prevue=datetime.utcnow() + timedelta(days=duree)
    )
    
    livre.quantite_disponible -= 1
    db.session.add(emprunt)
    db.session.commit()
    
    flash('Emprunt enregistré avec succès !', 'success')
    return redirect(url_for('emprunts'))

@app.route('/retourner_livre/<int:emprunt_id>')
def retourner_livre(emprunt_id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    emprunt = Emprunt.query.get_or_404(emprunt_id)
    
    if emprunt.statut == 'en_cours':
        emprunt.date_retour_effective = datetime.utcnow()
        emprunt.statut = 'retourne'
        
        livre = Livre.query.get(emprunt.livre_id)
        if livre:
            livre.quantite_disponible += 1
        
        db.session.commit()
        flash('Livre retourné avec succès !', 'success')
    else:
        flash('Ce livre a déjà été retourné', 'info')
    
    return redirect(url_for('emprunts'))

@app.route('/renouveler_emprunt/<int:emprunt_id>')
def renouveler_emprunt(emprunt_id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter', 'warning')
        return redirect(url_for('login'))
    
    emprunt = Emprunt.query.get_or_404(emprunt_id)
    
    if emprunt.statut == 'en_cours':
        emprunt.date_retour_prevue += timedelta(days=14)
        db.session.commit()
        flash('Emprunt renouvelé de 14 jours !', 'success')
    else:
        flash('Impossible de renouveler un emprunt déjà retourné', 'info')
    
    return redirect(url_for('emprunts'))

# ============ CREATION DE L'ADMIN ============
with app.app_context():
    db.create_all()
    print(f"✅ Base de données: {DB_PATH}")
    
    if not Utilisateur.query.filter_by(email='admin@bibliotheque.com').first():
        admin = Utilisateur(
            nom='Administrateur',
            email='admin@bibliotheque.com',
            mot_de_passe=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()
        print("✅ Administrateur créé avec succès!")

if __name__ == '__main__':
    print("=" * 50)
    print("🚀 Application démarrée sur http://127.0.0.1:5000")
    print("🔑 Identifiants: admin@bibliotheque.com / admin123")
    print("=" * 50)
    app.run(debug=True, host='127.0.0.1', port=5000)