# Ghost Protocol — Motor Cognitivo para Robô Autônomo

Framework Python de tomada de decisão cognitiva baseada puramente em IA para robôs móveis. Sem regras fixas: toda decisão comportamental é delegada a um LLM (GPT/Claude), que raciocina sobre o contexto completo construído pelo `CognitiveEngine`.

---

## Filosofia

> "Sem hardcode de comportamento. Sem regras fixas. A IA raciocina sobre estados simbólicos — decisões sempre contextuais."

O sistema adota o modelo: **percepção → contexto → prompt → decisão → execução**. O robô não decide com `if/else`, decide com linguagem natural.

---

## Arquitetura

```
[Sensores / Câmera / Microfone]
          │
          ▼
   CognitiveEngine.update_perception(state)
          │
          ├─> _update_knowledge()         ← atualiza objetos e pessoas conhecidos
          ├─> perception_history[]        ← janela de contexto (últimos N estados)
          │
          ▼
   CognitiveEngine.build_context_for_ai()
          │
          ├─> current_perception          ← estado atual
          ├─> recent_actions[]            ← últimas 3 ações executadas
          ├─> known_objects / people      ← memória de longo prazo
          ├─> novelty_score               ← 0.0 (repetitivo) a 1.0 (novo)
          └─> loop_detected               ← detecta comportamento cíclico
          │
          ▼
   CognitiveEngine.build_reasoning_prompt(context)
          │
          └─> Prompt estruturado → API OpenAI/Anthropic
          │
          ▼
   CognitiveEngine.parse_ai_decision(ai_response)
          │
          └─> JSON com:
               ├─> reasoning            ← análise em texto
               ├─> phase_decision       ← manter ou mudar fase
               ├─> attention            ← foco em objeto/pessoa
               ├─> loop_assessment      ← está em loop? como sair?
               ├─> next_intent          ← avoid_obstacle | explore | approach | ...
               └─> should_respond_vocally ← resposta em voz
          │
          ▼
   StateMachine.transition(recommended_phase)
          │
          └─> Execução da intent no hardware do robô
```

---

## Módulos

### `CognitiveEngine` (`cognitive_engine.py`)

Motor principal. Mantém todo o estado cognitivo do robô:

| Método | Função |
|---|---|
| `update_perception(state)` | Ingere novo estado sensorial e atualiza memória |
| `build_context_for_ai()` | Agrega tudo em um dict completo para o LLM |
| `build_reasoning_prompt(context)` | Gera o prompt JSON estruturado |
| `parse_ai_decision(response)` | Parseia a resposta JSON da IA com fallback seguro |
| `calculate_novelty()` | Score 0–1 baseado em novos objetos vs. repetição |
| `detect_behavioral_loop()` | Detecta repetição excessiva de intenções |
| `add_action(intent, result)` | Registra ação executada no histórico |
| `add_interaction(type, speaker, content)` | Registra interações com pessoas |

**Fallback de segurança**: se o parse da resposta da IA falhar, o engine retorna uma decisão conservadora: `explore` se caminho livre, `avoid_obstacle` se obstáculo detectado, `stop` se sem dados.

### `StateMachine` (`state_machine.py`)

Controla transições entre fases comportamentais com grafo de transições permitidas:

```
IDLE ──────────────► EXPLORING ◄──────────┐
 │                       │                 │
 ├──► INTERACTING ◄──────┤         NAVIGATING
 │         │             └──────────────► │
 └──► ATTENDING ◄──────────────────────── ┘
```

| Fase | Comportamento |
|---|---|
| `IDLE` | Parado, aguardando input |
| `EXPLORING` | Exploração livre do ambiente |
| `NAVIGATING` | Movimento para alvo específico |
| `INTERACTING` | Engajado com pessoa |
| `ATTENDING` | Focado em objeto de interesse |

**Proteções da StateMachine:**
- Transições inválidas são bloqueadas (grafo fixo)
- Timeout de permanência: após `max_phase_duration=20` iterações na mesma fase, força mudança
- Fases podem ser bloqueadas (`lock_phase`) e desbloqueadas

---

## Formato da decisão da IA

```json
{
  "reasoning": "Há uma cadeira bloqueando o caminho. Preciso desviar.",
  "phase_decision": {
    "should_change": false,
    "current_phase": "exploring",
    "recommended_phase": "exploring",
    "reason": "Mantém exploração após desvio"
  },
  "attention": {
    "should_focus": true,
    "target": "cadeira",
    "reason": "Obstáculo ativo"
  },
  "loop_assessment": {
    "is_stuck": false,
    "evidence": "",
    "recommendation": ""
  },
  "next_intent": {
    "intent": "avoid_obstacle",
    "style": "smooth",
    "priority": "high",
    "reason": "Cadeira a 35cm bloqueando caminho",
    "expected_outcome": "Desvio seguro e retomada da exploração"
  },
  "should_respond_vocally": {
    "respond": false,
    "response": "",
    "tone": ""
  }
}
```

---

## Dependências

```
openai / anthropic    # LLM para tomada de decisão
openai-whisper        # STT (fala do humano para o robô)
piper-tts             # TTS (fala do robô)
opencv-python         # Visão computacional
ultralytics (YOLO)    # Detecção de objetos
flask + flask-cors    # API REST para integração com hardware
python-dotenv         # Variáveis de ambiente (.env)
```

---

## Exemplo de uso

```python
from cognitive_engine import CognitiveEngine
from state_machine import StateMachine, RobotPhase

engine = CognitiveEngine(context_window_size=10)
sm = StateMachine()

# Ingere percepção dos sensores
engine.update_perception({
    "front_obstacle": True,
    "safe_distance": False,
    "objects": [{"label": "cadeira", "distance_cm": 35, "blocking_path": True}]
})

# Registra ação executada
engine.add_action("avoid_obstacle")

# Constrói contexto e prompt para a IA
context = engine.build_context_for_ai()
prompt = engine.build_reasoning_prompt(context)

# Envia para a IA → parseia resposta
# decision = parse_ai_decision(llm.complete(prompt))

# Atualiza fase conforme decisão
sm.transition(RobotPhase.EXPLORING, "Após desvio do obstáculo")
```
