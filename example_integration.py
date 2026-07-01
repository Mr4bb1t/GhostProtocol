"""
Exemplo de Integração Completa
Demonstra como usar todos os componentes juntos
"""

import json
import time
from ghost_protocol import GHOSTProtocol, IntentTranslator
from cognitive_engine import CognitiveEngine
from state_machine import StateMachine, RobotPhase, phase_str_to_enum


class RobotController:
    """
    Controlador principal do robô
    Orquestra todos os componentes
    """
    
    def __init__(self, api_key: str = None):
        """
        Args:
            api_key: Chave da API ChatGPT (ou similar)
        """
        # Componentes cognitivos
        self.ghost = GHOSTProtocol(safe_distance_threshold=50)
        self.engine = CognitiveEngine(context_window_size=10)
        self.state_machine = StateMachine(initial_phase=RobotPhase.IDLE)
        self.translator = IntentTranslator()
        
        # API da IA (placeholder)
        self.api_key = api_key
        
        # Estado de execução
        self.running = False
        self.cycle_count = 0
    
    def simulate_sensor_data(self, scenario: str = "normal") -> dict:
        """
        Simula dados de sensores para teste
        Em produção, isso viria do ESP32
        
        Args:
            scenario: Cenário a simular
        
        Returns:
            Dados de sensores simulados
        """
        scenarios = {
            "normal": {
                "objects": [
                    {"label": "mesa", "confidence": 0.85, "bbox": [0.2, 0.3, 0.3, 0.4]}
                ],
                "distance_cm": 120,
                "audio_event": None
            },
            "obstacle": {
                "objects": [
                    {"label": "cadeira", "confidence": 0.92, "bbox": [0.4, 0.3, 0.2, 0.4]}
                ],
                "distance_cm": 25,
                "audio_event": None
            },
            "interaction": {
                "objects": [
                    {"label": "pessoa", "confidence": 0.95, "bbox": [0.45, 0.2, 0.3, 0.6]}
                ],
                "distance_cm": 80,
                "audio_event": {
                    "type": "human_voice",
                    "confidence": 0.91,
                    "speaker": "emerson",
                    "content": "ei robô, vem aqui",
                    "addressed_to_robot": True,
                    "direction": "front"
                }
            },
            "empty": {
                "objects": [],
                "distance_cm": 200,
                "audio_event": None
            }
        }
        
        return scenarios.get(scenario, scenarios["normal"])
    
    def call_ai_api(self, prompt: str) -> str:
        """
        Chama API da IA (ChatGPT, DeepSeek, etc)
        
        Em produção, fazer request real:
        
        import openai
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
        
        Args:
            prompt: Prompt completo
        
        Returns:
            Resposta da IA em formato JSON
        """
        # Simulação de resposta da IA
        # Em produção, substituir por chamada real
        
        mock_response = {
            "reasoning": "Situação atual: ambiente seguro, sem interações ativas. Continuando exploração.",
            "phase_decision": {
                "should_change": False,
                "current_phase": self.state_machine.current_phase.value,
                "recommended_phase": "exploring",
                "reason": "Ambiente favorável para continuar mapeamento"
            },
            "attention": {
                "should_focus": False,
                "target": None,
                "reason": "Nenhum alvo prioritário detectado"
            },
            "loop_assessment": {
                "is_stuck": False,
                "evidence": "",
                "recommendation": ""
            },
            "next_intent": {
                "intent": "explore",
                "style": "smooth",
                "priority": "medium",
                "reason": "Continuar mapeamento do ambiente",
                "expected_outcome": "Descobrir novos objetos e áreas"
            },
            "should_respond_vocally": {
                "respond": False,
                "response": "",
                "tone": ""
            }
        }
        
        return json.dumps(mock_response, ensure_ascii=False)
    
    def send_to_esp32(self, command: dict):
        """
        Envia comando para ESP32
        
        Em produção:
        
        import requests
        response = requests.post(
            "http://esp32-ip/api/motor/command",
            json=command
        )
        
        Args:
            command: Comando motor formatado
        """
        print(f"\n[→ ESP32] Comando Motor:")
        print(json.dumps(command, indent=2))
    
    def speak(self, text: str, tone: str = "normal"):
        """
        Sintetiza e reproduz fala
        
        Em produção:
        
        from piper import synthesize
        audio = synthesize(text, voice="pt-br")
        play_audio(audio)
        
        Args:
            text: Texto a falar
            tone: Tom de voz
        """
        if text:
            print(f"\n[🔊 FALA] ({tone}): {text}")
    
    def process_cycle(self, sensor_data: dict):
        """
        Processa um ciclo cognitivo completo
        
        Args:
            sensor_data: Dados brutos dos sensores
        """
        self.cycle_count += 1
        print(f"\n{'='*60}")
        print(f"CICLO COGNITIVO #{self.cycle_count}")
        print(f"{'='*60}")
        
        # 1. PERCEPÇÃO - Limpar dados sensoriais
        print("\n[1/6] Limpeza Sensorial (GHOST Protocol)")
        
        visual_state = self.ghost.clean_visual_perception(
            detected_objects=sensor_data["objects"],
            distance_cm=sensor_data["distance_cm"]
        )
        
        audio_state = self.ghost.clean_audio_perception(
            audio_event=sensor_data.get("audio_event")
        )
        
        fused_state = self.ghost.fuse_multimodal_perception(
            visual_state,
            audio_state
        )
        
        print(f"  ✓ Estado Simbólico:")
        print(f"    - Obstáculo frontal: {fused_state['front_obstacle']}")
        print(f"    - Distância segura: {fused_state['safe_distance']}")
        print(f"    - Objetos: {len(fused_state['objects'])}")
        if "audio_event" in fused_state:
            print(f"    - Evento auditivo: {fused_state['audio_event']['detected']}")
        
        # 2. COGNIÇÃO - Atualizar engine cognitivo
        print("\n[2/6] Atualização Cognitiva")
        
        self.engine.update_perception(fused_state)
        self.ghost.add_to_history(fused_state)
        
        novelty = self.engine.calculate_novelty()
        loop_status = self.engine.detect_behavioral_loop()
        
        print(f"  ✓ Novelty: {novelty:.2f}")
        print(f"  ✓ Loop detectado: {loop_status['is_looping']}")
        
        # 3. DECISÃO - Consultar IA
        print("\n[3/6] Raciocínio (IA)")
        
        context = self.engine.build_context_for_ai()
        prompt = self.engine.build_reasoning_prompt(context)
        
        print(f"  → Enviando contexto para IA...")
        ai_response = self.call_ai_api(prompt)
        
        decision = self.engine.parse_ai_decision(ai_response)
        
        print(f"  ✓ Decisão recebida:")
        print(f"    - Raciocínio: {decision['reasoning'][:60]}...")
        print(f"    - Intenção: {decision['next_intent']['intent']}")
        print(f"    - Responder: {decision['should_respond_vocally']['respond']}")
        
        # 4. TRANSIÇÃO DE FASE
        print("\n[4/6] Gerenciamento de Fase")
        
        if decision["phase_decision"]["should_change"]:
            new_phase = phase_str_to_enum(
                decision["phase_decision"]["recommended_phase"]
            )
            
            success = self.state_machine.transition(
                new_phase,
                reason=decision["phase_decision"]["reason"]
            )
            
            if success:
                self.engine.update_phase(new_phase)
        else:
            print(f"  ✓ Mantém fase: {self.state_machine.current_phase.value}")
        
        # 5. EXECUÇÃO - Traduzir intenção
        print("\n[5/6] Tradução de Intenção")
        
        motor_command = self.translator.translate_intent(
            decision["next_intent"]
        )
        
        print(f"  ✓ Parâmetros motores:")
        print(f"    - Esquerda: {motor_command['left_speed']:.2f}")
        print(f"    - Direita: {motor_command['right_speed']:.2f}")
        print(f"    - Duração: {motor_command['duration_ms']}ms")
        
        # Envia para hardware
        self.send_to_esp32(motor_command)
        
        # Registra ação
        self.engine.add_action(
            intent=decision["next_intent"]["intent"],
            execution_result=motor_command
        )
        
        # 6. COMUNICAÇÃO - Resposta vocal
        print("\n[6/6] Resposta Vocal")
        
        if decision["should_respond_vocally"]["respond"]:
            self.speak(
                text=decision["should_respond_vocally"]["response"],
                tone=decision["should_respond_vocally"]["tone"]
            )
            
            # Registra interação
            self.engine.add_interaction(
                interaction_type="voice",
                speaker=fused_state.get("audio_event", {}).get("speaker"),
                content=fused_state.get("audio_event", {}).get("content"),
                response=decision["should_respond_vocally"]["response"]
            )
        else:
            print("  - Sem resposta vocal")
        
        # Status final
        print(f"\n{'─'*60}")
        print(self.engine.get_summary())
        print(f"{'─'*60}")
    
    def run_demo(self, scenarios: list = None, delay: float = 2.0):
        """
        Executa demonstração com cenários pré-definidos
        
        Args:
            scenarios: Lista de cenários a executar
            delay: Delay entre ciclos (segundos)
        """
        if scenarios is None:
            scenarios = ["empty", "normal", "obstacle", "interaction", "normal"]
        
        print("\n" + "="*60)
        print("DEMONSTRAÇÃO - SKYNET COGNITIVE SYSTEM")
        print("="*60)
        
        self.running = True
        
        for i, scenario in enumerate(scenarios):
            print(f"\n\n📍 CENÁRIO {i+1}/{len(scenarios)}: {scenario.upper()}")
            
            # Simula dados de sensor
            sensor_data = self.simulate_sensor_data(scenario)
            
            # Processa ciclo cognitivo
            self.process_cycle(sensor_data)
            
            # Delay entre ciclos
            if i < len(scenarios) - 1:
                print(f"\n⏳ Aguardando {delay}s até próximo ciclo...")
                time.sleep(delay)
        
        print("\n\n" + "="*60)
        print("DEMONSTRAÇÃO CONCLUÍDA")
        print("="*60)
        print(f"Total de ciclos: {self.cycle_count}")
        
        self.running = False


def main():
    """Função principal de demonstração"""
    
    # Cria controlador
    controller = RobotController()
    
    # Executa demo com diferentes cenários
    scenarios = [
        "empty",        # Ambiente vazio
        "normal",       # Objeto distante
        "obstacle",     # Obstáculo próximo
        "interaction",  # Pessoa chamando
        "normal",       # Volta ao normal
        "empty"         # Vazio novamente
    ]
    
    controller.run_demo(scenarios=scenarios, delay=1.5)


if __name__ == "__main__":
    main()
