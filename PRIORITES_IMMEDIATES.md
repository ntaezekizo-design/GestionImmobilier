# ⚡ PRIORITÉS IMMÉDIATES
## SIG Cadastral Burundi — Checklist Déploiement Burundi

**Date** : Décembre 2026  
**Audience** : Responsables Cadastre Burundi, Ministère Terres  
**Urgence** : CRITIQUE pour déploiement gouvernemental

---

## 🎯 RÉSUMÉ UNE PAGE

```
SITUATION ACTUELLE
  ✅ App sophistiquée (graphes de connaissances, IA/GNN)
  ❌ NON SÉCURISÉE (zéro authentification)
  ❌ NON SCALABLE (fichiers vs base de données)
  ❌ NON CONFORME (pas audit/backup/multi-langue)

STATUS PRODUCTION : 🔴 PAS PRÊTE

BLOCKERS CRITIQUES
  1. 🔴 Zéro authentification  → N'importe qui accède données
  2. 🔴 Données fichiers        → Perte irréversible possible
  3. 🔴 HTTP non-chiffré        → Interception données
  4. 🔴 Pas de backup           → Aucune récupération

SOLUTION
  18 semaines d'amélioration + ~$100k USD

RECOMMANDATION
  ✅ INVESTIR pour phases 1-3 (sécurité/opérations/multi-langue)
  ❌ NE PAS attendre redéveloppement (trop cher, trop long)

TIMELINE RÉALISTE
  Mois 1-2  : Sécurité + DB
  Mois 2-3  : Multi-langue + Monitoring
  Mois 3-4  : Exports + Rapports
  Mois 4-5  : Pilot test (1-2 communes)
  Mois 6+   : Déploiement gouvernement Burundi
```

---

## 📋 PHASE 1 : SÉCURITÉ (8 Semaines) — 🔴 URGENT

**But** : Rendre l'application sécurisée pour accès utilisateurs réels

### 1️⃣ Semaine 1-2 : Authentification RBAC

**Tâches** :
```
☐ Créer modèle User (SQLAlchemy)
   └─ Champs : username, email, password_hash, role, commune
   
☐ Implémenter login/logout (Flask-Login)
   └─ Routes : /login, /logout, /register
   
☐ Ajouter rôles RBAC
   └─ ADMIN, OFFICER, MANAGER, AUDITOR, VIEWER
   
☐ Protéger routes (@require_role)
   └─ Saisie : OFFICER+MANAGER
   └─ Approval : MANAGER+ADMIN
   └─ Reports : AUDITOR+MANAGER
   
☐ Implémenter sessions sécurisées
   └─ HttpOnly cookies + expiration
   
☐ Tests authentification
   └─ Login/logout/unauthorized access
```

**Deliverable** : App avec login fonctionnel, 3 niveaux accès testés

---

### 2️⃣ Semaine 2-3 : HTTPS + TLS

**Tâches** :
```
☐ Obtenir certificat SSL/TLS
   └─ Let's Encrypt (gratuit, auto-renew)
   
☐ Configurer serveur production
   └─ Nginx ou Apache (reverse proxy)
   └─ Port 443 HTTPS uniquement
   └─ Redirection 80→443
   
☐ Ajouter HSTS headers
   └─ Strict-Transport-Security: max-age=31536000
   
☐ Configuration sécurité
   └─ app.secret_key de Vault (jamais hardcodé)
   └─ Secure cookies (Secure, SameSite=Strict)
   
☐ Tests SSL/TLS
   └─ ssltest.ssllabs.com validation
```

**Deliverable** : App accessible en HTTPS, certificat valide

---

### 3️⃣ Semaine 3-4 : Encryption au Repos

**Tâches** :
```
☐ Chiffrer champs sensibles
   └─ CIN (numéro identification)
   └─ DOB (date de naissance)
   └─ Phone (numéro téléphone)
   └─ Address (adresse propriétaire)
   
☐ Setup encryption (cryptography lib)
   └─ AES-256 CBC mode
   └─ PBKDF2 key derivation
   
☐ Gestion clés maître
   └─ Stockage sécurisé (Vault ou env var)
   └─ Rotation annuelle
   
☐ Données existantes
   └─ Migration data/cadastre.ttl chiffré
   └─ Backup avant chiffrement
   
☐ Tests encryption
   └─ Données chiffrées en DB
   └─ Déchiffrement OK
   └─ Clé perdue = récupération impossible ✓
```

**Deliverable** : Données PII chiffrées, clés gérées

---

### 4️⃣ Semaine 4-5 : Audit Trail

**Tâches** :
```
☐ Créer table AuditLog (SQLAlchemy)
   ├─ user_id (qui)
   ├─ action (CREATE/UPDATE/DELETE)
   ├─ table_name (parcelles/titres/proprio)
   ├─ record_id (UUID)
   ├─ old_value (JSON)
   ├─ new_value (JSON)
   ├─ timestamp (UTC)
   ├─ ip_address
   └─ notes (justification)

☐ Intercepter toutes modifications
   └─ Décorateur @audit_log
   └─ Wrapper CRUD routes
   
☐ Implémenter immutable log
   └─ Append-only (jamais DELETE)
   └─ Signature des entrées (optionnel)
   
☐ Affichage audit trail
   └─ Route /audit-log (ADMIN only)
   └─ Filtres (user/date/action)
   └─ Export CSV
   
☐ Tests audit
   └─ Mutation enregistrée
   └─ Impossible modifier log
   └─ Rapports audit OK
```

**Deliverable** : Audit trail complet, immutable

---

### 5️⃣ Semaine 5-6 : CSRF/CORS Protection

**Tâches** :
```
☐ Activer CSRF protection (Flask-WTF)
   └─ Tokens sur toutes les forms
   └─ Validation serveur
   
☐ Configurer CORS (sécurisé)
   └─ Whitelist origins autorisés
   └─ Credentials required
   └─ Methods : GET/POST/PUT seulement
   
☐ Input validation
   └─ Sanitizer tous les inputs
   └─ Whitelist caractères acceptés
   └─ Max length contraints
   
☐ SPARQL injection prevention
   └─ Parameterized queries
   └─ Pas de string interpolation
   
☐ Tests sécurité
   └─ CSRF attacks rejetées
   └─ CORS violations bloquées
```

**Deliverable** : Protections CSRF/CORS active

---

### 6️⃣ Semaine 6-7 : Backup & Recovery

**Tâches** :
```
☐ Setup Backup Strategy
   ├─ Full backup daily (minuit)
   ├─ Incremental hourly (or WAL)
   ├─ Encryption AES-256
   ├─ Off-site replication (AWS/Azure)
   └─ Retention 3 ans minimum

☐ Implémenter backup script
   └─ PostgreSQL pg_dump (compressed)
   └─ RDF export Turtle (automated)
   └─ Vérification intégrité (checksum)
   └─ Upload encrypted to cloud
   
☐ Recovery procedures
   └─ Point-in-time restore capability
   └─ Test restore (hebdomadaire)
   └─ Documentation procédure
   └─ Timing mesurées (RTO/RPO)
   
☐ Disaster recovery setup
   └─ Hot standby server
   └─ Database replication
   └─ Failover automatique (ou semi-auto)
   
☐ Tests DRP
   └─ Restore from backup ✓
   └─ Failover test
   └─ Data integrity after restore
```

**Deliverable** : Backup automatisé, recovery testé, RTO < 1h

---

### 7️⃣ Semaine 7-8 : Testing & Documentation

**Tâches** :
```
☐ Security testing
   ├─ Penetration testing (externe)
   ├─ OWASP top 10 coverage
   ├─ SQL injection tests
   ├─ XSS vulnerability scan
   └─ Authentication bypass attempts

☐ Load testing
   ├─ 100 concurrent users
   ├─ 1000 parcelle queries
   ├─ Map rendering 10k+ parcels
   └─ SPARQL complex queries

☐ Documentation
   ├─ Security hardening guide
   ├─ Deployment checklist
   ├─ Admin procedures
   └─ Incident response plan

☐ Training équipe
   ├─ Administrateurs système
   ├─ Support personnel
   └─ Land officers
```

**Deliverable** : App sécurisée testée, documented

---

## ✅ PHASE 1 SUCCESS CRITERIA

Après 8 semaines, valider :

```
SECURITY
✓ Authentification active (login required)
✓ Rôles RBAC enforced (3+ levels)
✓ HTTPS/TLS 1.3+ configured
✓ Secrets never hardcoded
✓ CSRF/CORS protected
✓ Encryption en repos (CIN/DOB/phone)
✓ Audit trail enregistre 100% mutations
✓ Database persistence (PostgreSQL)

OPERATIONS
✓ Daily backup automated
✓ Point-in-time recovery works
✓ Failover strategy defined
✓ RTO/RPO < 1 hour
✓ Security testing passed
✓ Load test 100+ users ✓

DOCUMENTATION
✓ Security guide written
✓ Admin procedures documented
✓ Deployment steps verified
✓ Incident response plan ready
```

---

## 📊 PHASE 2 : OPÉRATIONS (6 Semaines)

**But** : Rendre opérationnel et multi-langue

### High-Level Tasks

```
Semaine 1-2  : Internationalization (i18n setup)
Semaine 2-3  : Traduction Kirundi + English
Semaine 3-4  : Monitoring (Prometheus + Grafana)
Semaine 4-5  : Performance tuning + optimization
Semaine 5-6  : Documentation API + Admin guide
```

**Output** : App FR/RN/EN, monitored, documented

---

## 📋 PHASE 3 : EXPORTS (4 Semaines)

**But** : Générer documents officiels

### High-Level Tasks

```
Semaine 1-2  : PDF Certificat cadastral
Semaine 2-3  : Excel bulk export
Semaine 3-4  : GIS export (Shapefile + GeoJSON)
```

**Output** : Certificats officiels, rapports, GIS-compatible

---

## 💰 BUDGET PHASE 1

```
Développement         : 60 jours-dev × $200/day      = $12,000
DevOps/Infrastructure : 20 jours × $250/day          = $5,000
Database (PostgreSQL) : Setup + licensing             = $2,000
SSL Certificates      : Let's Encrypt (gratuit)       = $0
Cloud storage (backup): AWS S3 ~$500/month × 12      = $6,000
─────────────────────────────────────────────────────────
TOTAL PHASE 1                                         ≈ $25,000
```

---

## ⏰ TIMELINE PHASE 1

```
Week 1-2    : Auth RBAC          (Team kick-off)
Week 2-3    : HTTPS/TLS          (Parallel: DB migration)
Week 3-4    : Encryption         (Testing: auth routes)
Week 4-5    : Audit Trail        (Testing: encryption)
Week 5-6    : Backup/Recovery    (Parallel: load testing)
Week 6-7    : Testing/Docs       (Finalize procedures)
Week 7-8    : Pilot test ready   (1 commune small test)
─────────────────────────────────
⏱️  TOTAL : 8 weeks (2 months) for security ✓
```

---

## 🎯 IMMEDIATE NEXT STEPS (This Month)

**If decision = "GO FORWARD"** :

```
☐ Week 1 : Budget approval (~$100k)
☐ Week 1 : Form dev team (2-3 Python devs)
☐ Week 1 : Allocate DevOps resource
☐ Week 2 : Infrastructure planning (servers, DB, backup)
☐ Week 2 : Start Phase 1 (Auth RBAC)
☐ Week 3 : Kickoff production migration plan
☐ Week 4 : First sprint delivered (login working)
```

**If decision = "EVALUATE FURTHER"** :

```
☐ Week 1 : Review DIAGNOSTIC_COMPLET.md (100 pages)
☐ Week 1 : Get quotes from 2-3 dev shops
☐ Week 2 : Cost/benefit analysis
☐ Week 2 : Feasibility study (infrastructure)
☐ Week 3 : Decision meeting
```

---

## ❌ WHAT NOT TO DO

```
❌ Deploy current version to government
   └─ No security = liability risk

❌ Wait for "perfect" version
   └─ Prototype-driven development is better

❌ Redevelop from scratch
   └─ Waste of time/money (this foundation is good)

❌ Skimp on Phase 1 (security)
   └─ All other phases depend on it

❌ Ignore multi-language requirement
   └─ Kirundi speakers are majority land officers

❌ Manual backups
   └─ Humans forget = data loss
```

---

## ✅ WHAT TO DO

```
✅ Invest Phase 1 (security) first
   └─ Unblock everything else

✅ Allocate budget + team NOW
   └─ 18-week timeline is realistic

✅ Treat security as non-negotiable
   └─ This is government data

✅ Plan multi-language from day 1
   └─ Not an afterthought

✅ Automate everything (backup, monitoring)
   └─ Manual process = failure point

✅ Test thoroughly before pilot
   └─ 1-2 communes test → governmentwide rollout
```

---

## 📞 DECISION REQUIRED

**Question pour Autorités Cadastrales Burundi** :

```
🤔 Approuver-vous les phases 1-3 (sécurité + opérations + exports)?
   👉 YES  → Allouer budget $100k, former équipe, commencer
   👉 NO   → Évaluer alternatives (redéveloppement coûte 5-10x plus)
   👉 ??? → Consulter DIAGNOSTIC_COMPLET.md + poser questions

⏰ Délai réponse souhaitée : [Date à définir]
```

---

## 📚 RESSOURCES COMPLÉMENTAIRES

**Documentation Complète** :
1. `README_BURUNDI_PRODUCTION.md` — Guide détaillé + architecture
2. `DIAGNOSTIC_COMPLET.md` ⭐ — Analyse 10 domaines (feuille de route complet)
3. `RESUME_EXECUTIF_BURUNDI.md` — Résumé pour décideurs
4. `PRIORITES_IMMEDIATES.md` — ✅ Ce document

**Pour Déploiement** :
- `RACCOURCI_DESKTOP.txt` — Guide utilisateur simple
- `app.py` — Code source
- `requirements.txt` — Dépendances Python

---

**Prochaine étape** : Validation budget + kickoff Phase 1

**Contact** : ENS EZE Technical Team

**Urgence** : CRITIQUE (blockers séurité)

---

© 2026 — ENS EZE | Burundi Land Information System | v1.1
