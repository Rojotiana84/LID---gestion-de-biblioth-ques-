from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import datetime, timedelta
from models import db, Livre, Membre, Emprunt

livres_bp = Blueprint('livres', __name__, url_prefix='/livres')

@livres_bp.route('/')
def livres():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    recherche = request.args.get('recherche', '')
    if recherche:
        livres = Livre.query.filter(
            (Livre.titre.contains(recherche)) | 
            (Livre.auteur.contains(recherche)) |
            (Livre.isbn.contains(recherche))
        ).all()
    else:
        livres = Livre.query.all()
    
    return render_template('livres.html', livres=livres, recherche=recherche)

@livres_bp.route('/ajouter', methods=['GET', 'POST'])
def ajouter_livre():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        titre = request.form.get('titre')
        auteur = request.form.get('auteur')
        isbn = request.form.get('isbn')
        annee = request.form.get('annee_publication', type=int)
        quantite = request.form.get('quantite', type=int, default=1)
        
        livre = Livre(
            titre=titre,
            auteur=auteur,
            isbn=isbn,
            annee_publication=annee,
            quantite=quantite,
            quantite_disponible=quantite
        )
        
        db.session.add(livre)
        db.session.commit()
        
        flash('Livre ajouté avec succès !', 'success')
        return redirect(url_for('livres.livres'))
    
    return render_template('ajouter_livre.html')

@livres_bp.route('/modifier/<int:id>', methods=['GET', 'POST'])
def modifier_livre(id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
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
        return redirect(url_for('livres.livres'))
    
    return render_template('modifier_livre.html', livre=livre)

@livres_bp.route('/supprimer/<int:id>')
def supprimer_livre(id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    livre = Livre.query.get_or_404(id)
    
    emprunts_actifs = Emprunt.query.filter_by(livre_id=id, statut='en_cours').count()
    if emprunts_actifs > 0:
        flash('Impossible de supprimer ce livre car il est actuellement emprunté', 'danger')
    else:
        db.session.delete(livre)
        db.session.commit()
        flash('Livre supprimé avec succès !', 'success')
    
    return redirect(url_for('livres.livres'))

@livres_bp.route('/membres')
def membres():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    recherche = request.args.get('recherche', '')
    if recherche:
        membres = Membre.query.filter(
            (Membre.nom.contains(recherche)) | 
            (Membre.prenom.contains(recherche)) |
            (Membre.email.contains(recherche))
        ).all()
    else:
        membres = Membre.query.all()
    
    return render_template('membres.html', membres=membres, recherche=recherche)

@livres_bp.route('/ajouter_membre', methods=['GET', 'POST'])
def ajouter_membre():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        membre = Membre(
            nom=request.form.get('nom'),
            prenom=request.form.get('prenom'),
            email=request.form.get('email'),
            telephone=request.form.get('telephone'),
            adresse=request.form.get('adresse')
        )
        
        db.session.add(membre)
        db.session.commit()
        flash('Membre ajouté avec succès !', 'success')
        return redirect(url_for('livres.membres'))
    
    return render_template('ajouter_membre.html')

@livres_bp.route('/modifier_membre/<int:id>', methods=['GET', 'POST'])
def modifier_membre(id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    membre = Membre.query.get_or_404(id)
    
    if request.method == 'POST':
        membre.nom = request.form.get('nom')
        membre.prenom = request.form.get('prenom')
        membre.email = request.form.get('email')
        membre.telephone = request.form.get('telephone')
        membre.adresse = request.form.get('adresse')
        
        db.session.commit()
        flash('Membre modifié avec succès !', 'success')
        return redirect(url_for('livres.membres'))
    
    return render_template('modifier_membre.html', membre=membre)

@livres_bp.route('/supprimer_membre/<int:id>')
def supprimer_membre(id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    membre = Membre.query.get_or_404(id)
    
    emprunts_actifs = Emprunt.query.filter_by(membre_id=id, statut='en_cours').count()
    if emprunts_actifs > 0:
        flash('Impossible de supprimer ce membre car il a des emprunts en cours', 'danger')
    else:
        db.session.delete(membre)
        db.session.commit()
        flash('Membre supprimé avec succès !', 'success')
    
    return redirect(url_for('livres.membres'))

@livres_bp.route('/emprunts')
def emprunts():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    emprunts = Emprunt.query.order_by(Emprunt.date_emprunt.desc()).all()
    livres = Livre.query.filter(Livre.quantite_disponible > 0).all()
    membres = Membre.query.filter_by(actif=True).all()
    
    return render_template('emprunts.html', 
                         emprunts=emprunts,
                         livres=livres,
                         membres=membres,
                         now=datetime.utcnow())

@livres_bp.route('/nouvel_emprunt', methods=['POST'])
def nouvel_emprunt():
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    livre_id = request.form.get('livre_id')
    membre_id = request.form.get('membre_id')
    duree = request.form.get('duree', type=int, default=14)
    
    livre = Livre.query.get(livre_id)
    if not livre or livre.quantite_disponible < 1:
        flash('Ce livre n\'est pas disponible', 'danger')
        return redirect(url_for('livres.emprunts'))
    
    emprunt = Emprunt(
        livre_id=livre_id,
        membre_id=membre_id,
        date_retour_prevue=datetime.utcnow() + timedelta(days=duree)
    )
    
    livre.quantite_disponible -= 1
    db.session.add(emprunt)
    db.session.commit()
    
    flash('Emprunt enregistré avec succès !', 'success')
    return redirect(url_for('livres.emprunts'))

@livres_bp.route('/retourner_livre/<int:emprunt_id>')
def retourner_livre(emprunt_id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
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
    
    return redirect(url_for('livres.emprunts'))

@livres_bp.route('/renouveler_emprunt/<int:emprunt_id>')
def renouveler_emprunt(emprunt_id):
    if 'utilisateur_id' not in session:
        flash('Veuillez vous connecter d\'abord', 'warning')
        return redirect(url_for('auth.login'))
    
    emprunt = Emprunt.query.get_or_404(emprunt_id)
    
    if emprunt.statut == 'en_cours':
        emprunt.date_retour_prevue += timedelta(days=14)
        db.session.commit()
        flash('Emprunt renouvelé de 14 jours !', 'success')
    else:
        flash('Impossible de renouveler un emprunt déjà retourné', 'info')
    
    return redirect(url_for('livres.emprunts'))