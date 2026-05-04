# ESATIC – Système de gestion des absences

Projet complet refondu avec :
- authentification par session
- rôles et permissions
- structure académique normalisée
- étudiants / enseignants / groupes / niveaux / filières
- séances de cours
- présences / absences
- justifications
- tableau de bord
- rapports
- audit log
- paramètres système

## Démarrage

```bash
cd backend
pip install -r requirements.txt
python init_db.py
python app.py
```

Ouvre ensuite : http://localhost:5000

## Comptes de test
- admin / admin123
- scolarite / scolarite123
- enseignant1 / ens123
- etudiant1 / etu123
