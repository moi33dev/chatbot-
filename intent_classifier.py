from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

# Nota: spaCy puede no estar disponible en el entorno.
# El clasificador incluye fallback a tokenización simple.
try:
    import spacy  # type: ignore
except Exception:  # pragma: no cover
    spacy = None



@dataclass(frozen=True)
class IntentResult:
    intent: str
    response: str
    matched_keywords: List[str]
    analysis: Dict[str, object]
    confidence: float


class KeywordIntentClassifier:
    """Clasificador por reglas (keywords) normalizando con spaCy.

    - No entrena modelos.
    - Usa match por tokens/lemas y subcadenas.
    - Retorna una respuesta y análisis básico.
    """

    def __init__(self) -> None:
        # Intención -> {keywords: [...], response: str, weight: ...}
        self.rules: Dict[str, Dict[str, object]] = {
            "saludo": {
                "keywords": ["hola", "buenos", "buenas", "saludos", "hey", "buenas tardes", "buenos dias"],
                "response": "¡Hola! Soy tu asistente. ¿En qué puedo ayudarte?",
                "weight": 1.0,
            },
            "despedida": {
                "keywords": ["adios", "chau", "hasta", "nos vemos", "bye", "gracias y adios"],
                "response": "¡Gracias por escribir! Si necesitas algo más, aquí estaré.",
                "weight": 1.0,
            },
            "horario": {
                "keywords": ["horario", "horas", "abierto", "abierta", "cerrado", "cierra", "atienden", "atencion", "atención"],
                "response": "Nuestro horario de atención es de lunes a viernes de 9:00 a 18:00.",
                "weight": 0.9,
            },
            "envios": {
                "keywords": ["envio", "envíos", "delivery", "llegar", "entrega", "tarda", "tardar", "se demora", "domicilio"],
                "response": "Los envíos se procesan en 24-48h hábiles y la entrega depende de tu zona. ¿De qué código postal se trata?",
                "weight": 0.95,
            },
            "devoluciones": {
                "keywords": ["devolucion", "devoluciones", "reembolso", "reembolsar", "cambio", "retorno"],
                "response": "Podés solicitar una devolución dentro de los 30 días desde la compra. Para ayudarte mejor, ¿tu producto está sin uso?",
                "weight": 1.0,
            },
            "estado_pedido": {
                "keywords": ["estado", "seguimiento", "rastreo", "tracking", "mi pedido", "como va", "en que va", "cuanto falta"],
                "response": "Para ver el estado necesito tu número de pedido o tracking. Enviámelo por favor.",
                "weight": 1.0,
            },
            "facturacion": {
                "keywords": ["factura", "facturación", "recibo", "comprobante", "emision", "emitir"],
                "response": "Podemos emitir la factura/comprobante. Decime si la necesitás a nombre de persona o empresa y la fecha de compra.",
                "weight": 0.9,
            },
            "tecnico": {
                "keywords": ["no funciona", "error", "problema", "fallo", "no abre", "no carga", "no puedo", "no puedo entrar"],
                "response": "Lamento el inconveniente. ¿Qué dispositivo/navegador usás y qué mensaje de error aparece?",
                "weight": 0.95,
            },
        }

        # Default
        self.fallback_intent = "no_entendido"
        self.fallback_response = (
            "No estoy seguro de haber entendido tu solicitud. "
            "¿Podés darme un poco más de detalle?"
        )

        # spaCy load with safe fallback
        self.nlp = self._load_spacy()
        self._keyword_patterns = self._compile_patterns(self.rules)

    def _load_spacy(self):
        # Intentar con modelo español; si no está, usar blank('es')
        try:
            return spacy.load("es_core_news_sm")
        except Exception:
            return spacy.blank("es")

    def _compile_patterns(self, rules: Dict[str, Dict[str, object]]):
        patterns: Dict[str, List[Tuple[str, re.Pattern[str]]]] = {}

        for intent, cfg in rules.items():
            kws: List[str] = list(cfg.get("keywords", []))  # type: ignore[assignment]
            compiled: List[Tuple[str, re.Pattern[str]]] = []
            for kw in kws:
                # Normalizamos espacios
                kw_norm = re.sub(r"\s+", " ", kw.strip().lower())
                # Match por subcadena con límites suaves (no estrictos para multi-palabra)
                # Ej: "buenos dias" debe poder aparecer.
                pat = re.compile(re.escape(kw_norm), re.IGNORECASE)
                compiled.append((kw_norm, pat))
            patterns[intent] = compiled

        return patterns

    @staticmethod
    def _normalize_text(nlp, text: str) -> Tuple[str, List[str]]:
        # Si spaCy no está disponible, hacemos tokenización simple.
        if nlp is None:
            tokens = re.findall(r"\w+", (text or "").lower(), flags=re.UNICODE)
            return " ".join(tokens), tokens

        doc = nlp(text)
        tokens: List[str] = []
        for t in doc:
            if t.is_space:
                continue
            tok = (t.lemma_.lower() if getattr(t, "lemma_", "") else t.lower_).strip()
            if tok:
                tokens.append(tok)
        joined = " ".join(tokens)
        return joined, tokens


    def classify(self, message: str) -> IntentResult:
        msg = (message or "").strip()
        if not msg:
            return IntentResult(
                intent=self.fallback_intent,
                response=self.fallback_response,
                matched_keywords=[],
                analysis={"reason": "empty_message"},
                confidence=0.0,
            )

        normalized_joined, tokens = self._normalize_text(self.nlp, msg)

        best_intent = self.fallback_intent
        best_score = 0.0
        best_matched: List[str] = []

        for intent, cfg in self.rules.items():
            keywords: List[str] = list(cfg.get("keywords", []))  # type: ignore[assignment]
            weight = float(cfg.get("weight", 1.0))

            matched: List[str] = []
            # Match por subcadena sobre el texto normalizado completo (más robusto para frases)
            for kw_norm, pat in self._keyword_patterns[intent]:
                if pat.search(normalized_joined):
                    matched.append(kw_norm)

            if not matched:
                continue

            # score heurístico: (matches / num_keywords) * weight
            score = (len(set(matched)) / max(1, len(set(keywords)))) * weight

            if score > best_score:
                best_score = score
                best_intent = intent
                best_matched = sorted(set(matched))

        if best_intent == self.fallback_intent:
            return IntentResult(
                intent=self.fallback_intent,
                response=self.fallback_response,
                matched_keywords=[],
                analysis={
                    "normalized_text": normalized_joined,
                    "reason": "no_rules_matched",
                },
                confidence=0.15,
            )

        response = str(self.rules[best_intent]["response"])
        return IntentResult(
            intent=best_intent,
            response=response,
            matched_keywords=best_matched,
            analysis={
                "normalized_text": normalized_joined,
                "rules_matched": best_matched,
            },
            confidence=min(0.99, float(best_score)),
        )

