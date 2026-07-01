"""
Cognitive Engine - Motor de Decisão Cognitiva para Robô
Sistema 100% orientado por IA - sem regras fixas

Baseado no modelo: intenção → percepção → decisão → execução
"""

import json
from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum


class RobotPhase(Enum):
    """Fases cognitivas do robô"""
    IDLE = "idle"
    EXPLORING = "exploring"
    NAVIGATING = "navigating"
    INTERACTING = "interacting"
    ATTENDING = "attending"


class CognitiveEngine:
    """
    Motor cognitivo que constrói contexto completo e deixa a IA decidir
    
    Princípios:
    - Sem hardcode de comportamento
    - Sem regras fixas
    - IA raciocina sobre estados simbólicos
    - Decisões sempre contextuais
    """
    
    def __init__(self, context_window_size: int = 10):
        """
        Args:
            context_window_size: Quantos estados manter no histórico
        """
        self.context_window_size = context_window_size
        
        # Estado atual
        self.current_phase = RobotPhase.IDLE
        self.attention_target = None
        
        # Histórico completo
        self.perception_history = []
        self.action_history = []
        self.interaction_history = []
        
        # Descobertas/conhecimento
        self.known_objects = {}
        self.known_people = {}
        self.spatial_map = {}
        
        # Tracking de comportamento
        self.last_intent = None
        self.repetition_count = 0
        self.novelty_score = 1.0
    
    def update_perception(self, perception_state: Dict):
        """
        Atualiza estado de percepção
        
        Args:
            perception_state: Estado limpo vindo do GHOST Protocol
        """
        # Adiciona timestamp se não tiver
        if "timestamp" not in perception_state:
            perception_state["timestamp"] = datetime.now().isoformat()
        
        # Adiciona ao histórico
        self.perception_history.append({
            "state": perception_state,
            "phase": self.current_phase.value
        })
        
        # Mantém janela de contexto
        if len(self.perception_history) > self.context_window_size:
            self.perception_history.pop(0)
        
        # Atualiza conhecimento
        self._update_knowledge(perception_state)
    
    def _update_knowledge(self, perception: Dict):
        """Atualiza base de conhecimento com novas percepções"""
        
        # Atualiza objetos conhecidos
        if "objects" in perception:
            for obj in perception["objects"]:
                label = obj.get("label")
                if label:
                    if label not in self.known_objects:
                        self.known_objects[label] = {
                            "first_seen": datetime.now().isoformat(),
                            "encounters": 0
                        }
                    self.known_objects[label]["encounters"] += 1
                    self.known_objects[label]["last_seen"] = datetime.now().isoformat()
        
        # Atualiza pessoas conhecidas
        if "audio_event" in perception:
            audio = perception["audio_event"]
            if audio.get("detected") and "speaker" in audio:
                speaker = audio["speaker"]
                if speaker != "unknown":
                    if speaker not in self.known_people:
                        self.known_people[speaker] = {
                            "first_interaction": datetime.now().isoformat(),
                            "interactions": 0
                        }
                    self.known_people[speaker]["interactions"] += 1
                    self.known_people[speaker]["last_interaction"] = datetime.now().isoformat()
    
    def add_action(self, intent: str, execution_result: Optional[Dict] = None):
        """
        Registra ação executada
        
        Args:
            intent: Intenção que foi executada
            execution_result: Resultado da execução (opcional)
        """
        action_entry = {
            "intent": intent,
            "timestamp": datetime.now().isoformat(),
            "phase": self.current_phase.value,
            "result": execution_result
        }
        
        self.action_history.append(action_entry)
        
        # Mantém janela de contexto
        if len(self.action_history) > self.context_window_size:
            self.action_history.pop(0)
        
        # Detecta repetição
        if intent == self.last_intent:
            self.repetition_count += 1
        else:
            self.repetition_count = 0
        
        self.last_intent = intent
    
    def add_interaction(
        self, 
        interaction_type: str,
        speaker: Optional[str] = None,
        content: Optional[str] = None,
        response: Optional[str] = None
    ):
        """
        Registra interação com humanos
        
        Args:
            interaction_type: Tipo (voice, gesture, etc)
            speaker: Quem interagiu
            content: Conteúdo da interação
            response: Resposta do robô
        """
        interaction = {
            "type": interaction_type,
            "speaker": speaker,
            "content": content,
            "response": response,
            "timestamp": datetime.now().isoformat()
        }
        
        self.interaction_history.append(interaction)
        
        # Mantém janela
        if len(self.interaction_history) > self.context_window_size:
            self.interaction_history.pop(0)
    
    def calculate_novelty(self) -> float:
        """
        Calcula quão nova é a situação atual
        
        Returns:
            Score 0.0-1.0 (0 = repetitivo, 1 = totalmente novo)
        """
        if not self.perception_history:
            return 1.0
        
        # Pega percepção atual
        current = self.perception_history[-1]["state"]
        
        # Compara com percepções anteriores
        if len(self.perception_history) < 2:
            return 1.0
        
        # Verifica se objetos mudaram
        current_objects = set(
            obj["label"] for obj in current.get("objects", [])
        )
        
        previous_objects = set(
            obj["label"] 
            for entry in self.perception_history[-5:-1]
            for obj in entry["state"].get("objects", [])
        )
        
        # Novos objetos = maior novelty
        new_objects = current_objects - previous_objects
        
        if not current_objects:
            novelty = 0.0
        else:
            novelty = len(new_objects) / len(current_objects)
        
        # Penaliza repetição de ações
        if self.repetition_count > 3:
            novelty *= 0.5
        
        self.novelty_score = min(1.0, novelty)
        return self.novelty_score
    
    def detect_behavioral_loop(self) -> Dict:
        """
        Detecta se robô está em loop comportamental
        
        Returns:
            {
                "is_looping": bool,
                "evidence": str,
                "recommendation": str
            }
        """
        # Verifica repetição excessiva
        if self.repetition_count > 5:
            return {
                "is_looping": True,
                "evidence": f"Mesma intenção '{self.last_intent}' repetida {self.repetition_count}x",
                "recommendation": "Mudar estratégia ou fase"
            }
        
        # Verifica novelty baixo
        if self.novelty_score < 0.2:
            return {
                "is_looping": True,
                "evidence": f"Novelty muito baixo: {self.novelty_score:.2f}",
                "recommendation": "Explorar nova área ou aguardar input"
            }
        
        return {
            "is_looping": False,
            "evidence": "",
            "recommendation": ""
        }
    
    def build_context_for_ai(self) -> Dict:
        """
        Constrói contexto completo para a IA
        
        Retorna tudo que a IA precisa saber para decidir
        """
        # Percepção atual
        current_perception = (
            self.perception_history[-1]["state"] 
            if self.perception_history else {}
        )
        
        # Contexto recente
        recent_perceptions = [
            entry["state"] 
            for entry in self.perception_history[-3:]
        ]
        
        recent_actions = [
            entry["intent"] 
            for entry in self.action_history[-3:]
        ]
        
        # Conhecimento
        known_objects_summary = {
            label: info["encounters"] 
            for label, info in self.known_objects.items()
        }
        
        known_people_summary = {
            name: info["interactions"] 
            for name, info in self.known_people.items()
        }
        
        # Métricas
        novelty = self.calculate_novelty()
        loop_status = self.detect_behavioral_loop()
        
        # Monta contexto completo
        context = {
            "current_perception": current_perception,
            "recent_perceptions": recent_perceptions,
            "recent_actions": recent_actions,
            "current_phase": self.current_phase.value,
            "attention_target": self.attention_target,
            "known_objects": known_objects_summary,
            "known_people": known_people_summary,
            "novelty_score": novelty,
            "loop_detected": loop_status,
            "last_interactions": self.interaction_history[-2:] if self.interaction_history else []
        }
        
        return context
    
    def build_reasoning_prompt(self, context: Dict) -> str:
        """
        Constrói prompt para a IA raciocinar sobre contexto
        
        Args:
            context: Contexto construído por build_context_for_ai()
        
        Returns:
            Prompt formatado para envio à IA
        """
        
        prompt = f"""Você é o sistema cognitivo de um robô móvel autônomo.

## CONTEXTO ATUAL

**Percepção Imediata:**
```json
{json.dumps(context["current_perception"], indent=2, ensure_ascii=False)}
```

**Fase Atual:** {context["current_phase"]}
**Alvo de Atenção:** {context.get("attention_target", "nenhum")}

**Ações Recentes:** {", ".join(context["recent_actions"]) if context["recent_actions"] else "nenhuma"}

**Objetos Conhecidos:** {len(context["known_objects"])} tipos
**Pessoas Conhecidas:** {len(context["known_people"])} pessoas

**Métricas:**
- Novelty: {context["novelty_score"]:.2f}
- Loop detectado: {context["loop_detected"]["is_looping"]}

---

## SUA MISSÃO

Analise a situação e decida a próxima ação. Responda APENAS com JSON:

```json
{{
  "reasoning": "Análise da situação atual em 2-3 frases",
  
  "phase_decision": {{
    "should_change": true/false,
    "current_phase": "{context["current_phase"]}",
    "recommended_phase": "idle|exploring|navigating|interacting|attending",
    "reason": "Por que mudar ou manter fase"
  }},
  
  "attention": {{
    "should_focus": true/false,
    "target": "objeto ou pessoa para focar atenção",
    "reason": "Por que focar neste alvo"
  }},
  
  "loop_assessment": {{
    "is_stuck": true/false,
    "evidence": "Evidência de comportamento repetitivo",
    "recommendation": "Como sair do loop se detectado"
  }},
  
  "next_intent": {{
    "intent": "avoid_obstacle|explore|stop|approach|retreat|interact",
    "style": "smooth|normal|urgent",
    "priority": "low|medium|high",
    "reason": "Por que esta é a melhor ação agora",
    "expected_outcome": "O que espero alcançar"
  }},
  
  "should_respond_vocally": {{
    "respond": true/false,
    "response": "texto da resposta se respond=true",
    "tone": "curious|friendly|informative|urgent"
  }}
}}
```

**REGRAS IMPORTANTES:**
- Seja honesto sobre incertezas
- Se detectou loop, sugira mudança significativa
- Se pessoa falou diretamente, considere responder
- Priorize segurança (evite colisões)
- Seja proativo mas não intrusivo
"""
        
        return prompt
    
    def parse_ai_decision(self, ai_response: str) -> Dict:
        """
        Parse da resposta JSON da IA
        
        Args:
            ai_response: Resposta da API
        
        Returns:
            Dict com decisão parseada ou fallback
        """
        try:
            # Remove markdown code blocks
            cleaned = ai_response.strip()
            
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```")[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
            
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            
            # Extrai JSON
            if "{" in cleaned and "}" in cleaned:
                start = cleaned.find("{")
                end = cleaned.rfind("}") + 1
                cleaned = cleaned[start:end]
            
            # Parse
            decision = json.loads(cleaned)
            
            # Validação básica
            required_keys = ["reasoning", "phase_decision", "next_intent"]
            for key in required_keys:
                if key not in decision:
                    raise ValueError(f"Missing required key: {key}")
            
            return decision
            
        except Exception as e:
            print(f"[!] Erro ao parsear resposta da IA: {e}")
            print(f"[!] Resposta recebida: {ai_response[:300]}")
            return self._get_fallback_decision()
    
    def _get_fallback_decision(self) -> Dict:
        """
        Decisão de fallback se IA falhar
        
        Comportamento seguro padrão
        """
        # Se tem obstáculo próximo, evita
        if self.perception_history:
            last = self.perception_history[-1]["state"]
            if not last.get("safe_distance", True):
                intent = "avoid_obstacle"
            else:
                intent = "explore"
        else:
            intent = "stop"
        
        return {
            "reasoning": "Fallback mode - AI parsing failed",
            "phase_decision": {
                "should_change": False,
                "current_phase": self.current_phase.value,
                "recommended_phase": self.current_phase.value,
                "reason": "Mantém fase atual por segurança"
            },
            "attention": {
                "should_focus": False,
                "target": None,
                "reason": ""
            },
            "loop_assessment": {
                "is_stuck": False,
                "evidence": "",
                "recommendation": ""
            },
            "next_intent": {
                "intent": intent,
                "style": "smooth",
                "priority": "medium",
                "reason": "Fallback behavior",
                "expected_outcome": "Safe operation"
            },
            "should_respond_vocally": {
                "respond": False,
                "response": "",
                "tone": ""
            }
        }
    
    def update_phase(self, new_phase: RobotPhase):
        """Atualiza fase do robô"""
        old_phase = self.current_phase
        self.current_phase = new_phase
        print(f"[*] 🔄 Mudança de fase: {old_phase.value} → {new_phase.value}")
    
    def get_summary(self) -> str:
        """Retorna resumo do estado cognitivo"""
        return f"""
╔══════════════════════════════════════════════╗
║         ESTADO COGNITIVO DO ROBÔ             ║
╚══════════════════════════════════════════════╝

Fase: {self.current_phase.value}
Atenção: {self.attention_target or "livre"}

Conhecimento:
  - Objetos conhecidos: {len(self.known_objects)}
  - Pessoas conhecidas: {len(self.known_people)}

Histórico:
  - Percepções: {len(self.perception_history)}
  - Ações: {len(self.action_history)}
  - Interações: {len(self.interaction_history)}

Métricas:
  - Novelty: {self.novelty_score:.2f}
  - Repetição: {self.repetition_count}x
"""


if __name__ == "__main__":
    # Teste básico
    print("=== COGNITIVE ENGINE - TESTE ===\n")
    
    engine = CognitiveEngine()
    
    # Simula percepção
    perception = {
        "front_obstacle": True,
        "safe_distance": False,
        "objects": [
            {"label": "cadeira", "distance_cm": 35, "blocking_path": True}
        ]
    }
    
    engine.update_perception(perception)
    
    # Simula ação
    engine.add_action("avoid_obstacle")
    
    # Constrói contexto
    context = engine.build_context_for_ai()
    
    print("Contexto para IA:")
    print(json.dumps(context, indent=2, ensure_ascii=False))
    
    print("\n" + engine.get_summary())
