"""
State Machine - Gerenciamento de Fases Cognitivas do Robô
Controla transições entre estados comportamentais
"""

from enum import Enum
from typing import Set, List, Optional


class RobotPhase(Enum):
    """
    Fases cognitivas do robô
    
    IDLE: Parado, esperando input
    EXPLORING: Explorando ambiente
    NAVIGATING: Indo para algum lugar específico
    INTERACTING: Interagindo com pessoa
    ATTENDING: Focado em algo/alguém
    """
    IDLE = "idle"
    EXPLORING = "exploring"
    NAVIGATING = "navigating"
    INTERACTING = "interacting"
    ATTENDING = "attending"


class StateMachine:
    """
    Máquina de estados para transições de fase
    
    Controla quais transições são válidas e previne loops
    """
    
    # Fases em ordem lógica (para debug/visualização)
    PHASE_ORDER = [
        RobotPhase.IDLE,
        RobotPhase.EXPLORING,
        RobotPhase.NAVIGATING,
        RobotPhase.INTERACTING,
        RobotPhase.ATTENDING
    ]
    
    # Transições permitidas (de -> para)
    ALLOWED_TRANSITIONS = {
        RobotPhase.IDLE: {
            RobotPhase.EXPLORING,
            RobotPhase.INTERACTING,
            RobotPhase.ATTENDING
        },
        RobotPhase.EXPLORING: {
            RobotPhase.IDLE,
            RobotPhase.NAVIGATING,
            RobotPhase.INTERACTING,
            RobotPhase.ATTENDING
        },
        RobotPhase.NAVIGATING: {
            RobotPhase.IDLE,
            RobotPhase.EXPLORING,
            RobotPhase.INTERACTING,
            RobotPhase.ATTENDING
        },
        RobotPhase.INTERACTING: {
            RobotPhase.IDLE,
            RobotPhase.EXPLORING,
            RobotPhase.ATTENDING
        },
        RobotPhase.ATTENDING: {
            RobotPhase.IDLE,
            RobotPhase.EXPLORING,
            RobotPhase.INTERACTING
        }
    }
    
    def __init__(self, initial_phase: RobotPhase = RobotPhase.IDLE):
        """
        Args:
            initial_phase: Fase inicial do robô
        """
        self.current_phase = initial_phase
        self.phase_history: List[RobotPhase] = [initial_phase]
        self.locked_phases: Set[RobotPhase] = set()
        
        # Tracking de permanência
        self.phase_duration = 0  # Quantas iterações na mesma fase
        self.max_phase_duration = 20  # Limite antes de forçar mudança
    
    def can_transition(self, to_phase: RobotPhase) -> bool:
        """
        Verifica se transição é permitida
        
        Args:
            to_phase: Fase destino
        
        Returns:
            True se transição é válida
        """
        # Não pode ir para fase bloqueada
        if to_phase in self.locked_phases:
            return False
        
        # Não pode ficar na mesma fase indefinidamente
        if to_phase == self.current_phase:
            if self.phase_duration >= self.max_phase_duration:
                return False  # Força mudança
        
        # Verifica se transição é permitida
        allowed = self.ALLOWED_TRANSITIONS.get(self.current_phase, set())
        
        # Sempre pode ficar na mesma fase (até o limite)
        if to_phase == self.current_phase:
            return self.phase_duration < self.max_phase_duration
        
        return to_phase in allowed
    
    def transition(self, to_phase: RobotPhase, reason: str = "") -> bool:
        """
        Tenta transição para nova fase
        
        Args:
            to_phase: Fase destino
            reason: Razão da transição (para log)
        
        Returns:
            True se transição foi bem-sucedida
        """
        if not self.can_transition(to_phase):
            print(f"[!] Transição bloqueada: {self.current_phase.value} → {to_phase.value}")
            return False
        
        # Se mudou de fase, reseta contador
        if to_phase != self.current_phase:
            old_phase = self.current_phase
            self.current_phase = to_phase
            self.phase_history.append(to_phase)
            self.phase_duration = 0
            
            print(f"[*] Transição: {old_phase.value} → {to_phase.value}")
            if reason:
                print(f"    Razão: {reason}")
        else:
            # Permaneceu na mesma fase
            self.phase_duration += 1
        
        return True
    
    def lock_phase(self, phase: RobotPhase, reason: str = ""):
        """
        Bloqueia permanentemente uma fase
        
        Args:
            phase: Fase a bloquear
            reason: Razão do bloqueio
        """
        self.locked_phases.add(phase)
        print(f"[*] Fase bloqueada: {phase.value}")
        if reason:
            print(f"    Razão: {reason}")
    
    def unlock_phase(self, phase: RobotPhase):
        """Desbloqueia uma fase previamente bloqueada"""
        if phase in self.locked_phases:
            self.locked_phases.remove(phase)
            print(f"[*] Fase desbloqueada: {phase.value}")
    
    def get_allowed_transitions(self) -> Set[RobotPhase]:
        """Retorna fases para as quais pode transicionar agora"""
        allowed = self.ALLOWED_TRANSITIONS.get(self.current_phase, set())
        
        # Remove fases bloqueadas
        allowed = allowed - self.locked_phases
        
        # Remove fase atual se excedeu duração
        if self.phase_duration >= self.max_phase_duration:
            allowed.discard(self.current_phase)
        
        return allowed
    
    def should_force_transition(self) -> bool:
        """
        Verifica se deve forçar mudança de fase
        
        Returns:
            True se está muito tempo na mesma fase
        """
        return self.phase_duration >= self.max_phase_duration
    
    def suggest_next_phase(
        self,
        has_obstacle: bool = False,
        has_interaction: bool = False,
        has_target: bool = False
    ) -> Optional[RobotPhase]:
        """
        Sugere próxima fase baseada em contexto
        
        Esta é uma heurística simples. A IA deve fazer a decisão final.
        
        Args:
            has_obstacle: Tem obstáculo próximo
            has_interaction: Alguém está interagindo
            has_target: Tem alvo de atenção/navegação
        
        Returns:
            Sugestão de fase ou None
        """
        # Se alguém está interagindo, prioriza
        if has_interaction:
            return RobotPhase.INTERACTING
        
        # Se tem alvo específico, navega
        if has_target:
            return RobotPhase.NAVIGATING
        
        # Se tem obstáculo e está explorando, fica explorando
        if has_obstacle and self.current_phase == RobotPhase.EXPLORING:
            return RobotPhase.EXPLORING
        
        # Se está idle muito tempo, começa a explorar
        if self.current_phase == RobotPhase.IDLE and self.phase_duration > 5:
            return RobotPhase.EXPLORING
        
        # Default: mantém fase atual
        return self.current_phase
    
    def get_status(self) -> dict:
        """Retorna status atual da máquina de estados"""
        return {
            "current_phase": self.current_phase.value,
            "phase_duration": self.phase_duration,
            "locked_phases": [p.value for p in self.locked_phases],
            "allowed_transitions": [p.value for p in self.get_allowed_transitions()],
            "should_force_change": self.should_force_transition(),
            "history_length": len(self.phase_history),
            "recent_history": [p.value for p in self.phase_history[-5:]]
        }


def phase_str_to_enum(phase_str: str) -> RobotPhase:
    """Converte string para enum de fase"""
    mapping = {
        "idle": RobotPhase.IDLE,
        "exploring": RobotPhase.EXPLORING,
        "navigating": RobotPhase.NAVIGATING,
        "interacting": RobotPhase.INTERACTING,
        "attending": RobotPhase.ATTENDING
    }
    return mapping.get(phase_str.lower(), RobotPhase.IDLE)


def phase_enum_to_str(phase: RobotPhase) -> str:
    """Converte enum para string"""
    return phase.value


if __name__ == "__main__":
    print("=== STATE MACHINE - TESTE ===\n")
    
    sm = StateMachine()
    
    print("Estado inicial:")
    print(f"  Fase: {sm.current_phase.value}")
    print(f"  Transições permitidas: {[p.value for p in sm.get_allowed_transitions()]}")
    print()
    
    # Teste: idle -> exploring
    print("Teste: idle → exploring")
    success = sm.transition(RobotPhase.EXPLORING, "Iniciando exploração")
    print(f"  Resultado: {'✓ OK' if success else '✗ BLOQUEADO'}")
    print()
    
    # Teste: exploring -> navigating
    print("Teste: exploring → navigating")
    success = sm.transition(RobotPhase.NAVIGATING, "Alvo detectado")
    print(f"  Resultado: {'✓ OK' if success else '✗ BLOQUEADO'}")
    print()
    
    # Teste: navigating -> interacting
    print("Teste: navigating → interacting")
    success = sm.transition(RobotPhase.INTERACTING, "Pessoa chamou")
    print(f"  Resultado: {'✓ OK' if success else '✗ BLOQUEADO'}")
    print()
    
    # Teste: bloquear fase
    print("Teste: Bloquear exploring")
    sm.lock_phase(RobotPhase.EXPLORING, "Área já totalmente mapeada")
    print()
    
    # Teste: tentar ir para fase bloqueada
    print("Teste: interacting → exploring (bloqueada)")
    success = sm.transition(RobotPhase.EXPLORING)
    print(f"  Resultado: {'✓ OK' if success else '✗ BLOQUEADO'}")
    print()
    
    # Teste: sugestão de fase
    print("Teste: Sugestão de próxima fase")
    suggestion = sm.suggest_next_phase(
        has_obstacle=False,
        has_interaction=False,
        has_target=True
    )
    print(f"  Sugerido: {suggestion.value if suggestion else 'nenhum'}")
    print()
    
    # Status final
    print("\nStatus final:")
    status = sm.get_status()
    for key, value in status.items():
        print(f"  {key}: {value}")
    
    print("\n[+] Teste completo!")
