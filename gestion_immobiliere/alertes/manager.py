"""
Système de gestion des alertes (webhooks, emails, logs)
Notifie les administrateurs sur mutations à haut risque
"""

import logging
from datetime import datetime
from typing import List, Dict
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class AlerteHandler(ABC):
    """Interface pour les gestionnaires d'alerte"""
    
    @abstractmethod
    def envoyer(self, alerte: Dict) -> bool:
        """Envoie une alerte, retourne True si succès"""
        pass


class LogAlertHandler(AlerteHandler):
    """Enregistre les alertes dans les logs"""
    
    def envoyer(self, alerte: Dict) -> bool:
        try:
            niveau = "CRITICAL" if alerte.get("score", 0) > 0.8 else "WARNING"
            log_level = getattr(logging, niveau, logging.WARNING)
            
            logger.log(log_level, f"""
╔════════════════════════════════════════════════════════════════╗
║ ALERTE FRAUDE — Mutation suspecte détectée                     ║
╠════════════════════════════════════════════════════════════════╣
║ ID Mutation:        {alerte.get('mutation_id', 'N/A')}
║ Date:               {alerte.get('date', 'N/A')}
║ Type:               {alerte.get('type', 'N/A')}
║ Prix (Fbu):         {alerte.get('prix', 0):,.0f}
║ Vendeur:            {alerte.get('vendeur', 'N/A')}
║ Acheteur:           {alerte.get('acheteur', 'N/A')}
║ Score risque:       {alerte.get('score', 0):.2f}
║ Niveau:             {alerte.get('niveau', 'N/A')}
║ Raisons:            {alerte.get('raisons', 'N/A')}
╚════════════════════════════════════════════════════════════════╝
            """)
            return True
        except Exception as e:
            logger.error(f"Erreur enregistrement alerte: {e}")
            return False


class EmailAlertHandler(AlerteHandler):
    """Envoie des alertes par email (optionnel)"""
    
    def __init__(self, smtp_config: Dict = None):
        self.enabled = smtp_config is not None and smtp_config.get("enabled", False)
        self.smtp_server = smtp_config.get("server") if smtp_config else None
        self.smtp_port = smtp_config.get("port", 587) if smtp_config else 587
        self.sender = smtp_config.get("sender") if smtp_config else None
        self.password = smtp_config.get("password") if smtp_config else None
        self.recipients = smtp_config.get("recipients", []) if smtp_config else []
    
    def envoyer(self, alerte: Dict) -> bool:
        if not self.enabled:
            return False
        
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            # Construire le message
            msg = MIMEMultipart()
            msg["From"] = self.sender
            msg["To"] = ", ".join(self.recipients)
            msg["Subject"] = f"🚨 ALERTE FRAUDE — Mutation {alerte.get('type', 'N/A')} suspecte"
            
            body = f"""
Alerte fraude — Mutation détectée

Détails de la mutation:
  - ID: {alerte.get('mutation_id', 'N/A')}
  - Date: {alerte.get('date', 'N/A')}
  - Type: {alerte.get('type', 'N/A')}
  - Prix: {alerte.get('prix', 0):,.0f} Fbu
  - Vendeur: {alerte.get('vendeur', 'N/A')}
  - Acheteur: {alerte.get('acheteur', 'N/A')}

Analyse IA:
  - Score risque: {alerte.get('score', 0):.2f} (0.0–1.0)
  - Niveau: {alerte.get('niveau', 'N/A')}
  - Raisons: {alerte.get('raisons', 'N/A')}

Action recommandée:
  Consulter le tableau de bord mutations suspectes pour investigation complète.

Timestamp: {datetime.now().isoformat()}
            """
            
            msg.attach(MIMEText(body, "plain"))
            
            # Envoyer
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender, self.password)
                server.send_message(msg)
            
            logger.info(f"Email d'alerte envoyé à {len(self.recipients)} destinataire(s)")
            return True
        
        except Exception as e:
            logger.error(f"Erreur envoi email alerte: {e}")
            return False


class WebhookAlertHandler(AlerteHandler):
    """Envoie les alertes vers un endpoint HTTP (webhook)"""
    
    def __init__(self, webhook_url: str = None):
        self.enabled = webhook_url is not None
        self.webhook_url = webhook_url
    
    def envoyer(self, alerte: Dict) -> bool:
        if not self.enabled:
            return False
        
        try:
            import requests
            import json
            
            payload = {
                "type": "mutation_fraude_alert",
                "timestamp": datetime.now().isoformat(),
                "alerte": alerte,
            }
            
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=10,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code in [200, 201, 202, 204]:
                logger.info(f"Webhook d'alerte envoyé avec succès ({response.status_code})")
                return True
            else:
                logger.warning(f"Webhook d'alerte retourne {response.status_code}")
                return False
        
        except Exception as e:
            logger.error(f"Erreur envoi webhook alerte: {e}")
            return False


class AlerteManager:
    """Gestionnaire central des alertes"""
    
    def __init__(self, config: Dict = None):
        self.handlers: List[AlerteHandler] = []
        self.config = config or {}
        
        # Initialiser les handlers
        self.handlers.append(LogAlertHandler())  # Toujours actif
        
        if self.config.get("email", {}).get("enabled"):
            self.handlers.append(EmailAlertHandler(self.config["email"]))
        
        if self.config.get("webhook", {}).get("enabled"):
            webhook_url = self.config["webhook"].get("url")
            self.handlers.append(WebhookAlertHandler(webhook_url))
    
    def verifier_et_alerter(self, mutation_data: Dict, score_ia: float, raisons: List[str]) -> bool:
        """Vérifie une mutation et envoie une alerte si conditions rencontrées"""
        
        prix = mutation_data.get("prix", 0)
        
        # Seuils d'alerte (configurables)
        SEUIL_PRIX = self.config.get("seuil_prix_alerte", 100_000_000)  # 100M Fbu
        SEUIL_IA = self.config.get("seuil_ia_alerte", 0.8)  # 0.8
        
        # Évaluer si alerte nécessaire
        alerte_prix = prix > 0 and prix > SEUIL_PRIX
        alerte_ia = score_ia > SEUIL_IA
        
        if not (alerte_prix or alerte_ia):
            return False
        
        # Construire le payload d'alerte
        alerte = {
            "mutation_id": mutation_data.get("id", "N/A"),
            "date": mutation_data.get("date", "N/A"),
            "type": mutation_data.get("type", "N/A"),
            "prix": prix,
            "vendeur": mutation_data.get("vendeur", "N/A"),
            "acheteur": mutation_data.get("acheteur", "N/A"),
            "score": score_ia,
            "niveau": "CRITIQUE" if score_ia > 0.8 else ("MOYEN" if score_ia > 0.5 else "NORMAL"),
            "raisons": ", ".join(raisons) if raisons else "N/A",
            "motif_alerte": [],
        }
        
        if alerte_prix:
            alerte["motif_alerte"].append(f"Prix très élevé: {prix:,.0f} Fbu (> {SEUIL_PRIX:,.0f})")
        if alerte_ia:
            alerte["motif_alerte"].append(f"Score IA fraude: {score_ia:.2f} (> {SEUIL_IA})")
        
        alerte["motif_alerte"] = " | ".join(alerte["motif_alerte"])
        
        # Envoyer via tous les handlers
        resultats = []
        for handler in self.handlers:
            try:
                resultats.append(handler.envoyer(alerte))
            except Exception as e:
                logger.error(f"Erreur handler {handler.__class__.__name__}: {e}")
                resultats.append(False)
        
        return any(resultats)
