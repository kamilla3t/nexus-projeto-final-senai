"""Testes da interface de atendimento mobile-first (issue #13).

Validam que os templates do chat renderizam corretamente e que os estados
da tela (entrada, mensagens, carregamento, erro e sem conhecimento) existem.
Não dependem de banco de dados (``SimpleTestCase``).
"""

from datetime import datetime
from types import SimpleNamespace

from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase


def _mensagem(role, content, created_at=None, insufficient=False):
    """Monta uma mensagem de exemplo no formato esperado pelo template."""
    return SimpleNamespace(
        role=role,
        content=content,
        created_at=created_at,
        insufficient=insufficient,
    )


class ChatTemplateTestCase(SimpleTestCase):
    """Renderiza ``chat/chat.html`` em seus diferentes estados."""

    def render(self, **contexto):
        # Contexto base evita ruído de log de variáveis ausentes; cada teste
        # sobrescreve apenas o estado que deseja exercitar.
        base = {"mensagens": [], "carregando": False, "erro": False}
        base.update(contexto)
        return render_to_string("chat/chat.html", base)

    def test_entrada_do_chat_sem_mensagens(self):
        """Sem mensagens, exibe a entrada com boas-vindas e exemplos."""
        html = self.render()
        self.assertIn("chat__welcome", html)
        self.assertIn("Olá! Como posso ajudar?", html)
        self.assertIn("chat__suggestion", html)

    def test_area_de_conversa_e_formulario(self):
        """A tela possui área de mensagens, formulário e label acessível."""
        request = RequestFactory().get("/")
        html = render_to_string(
            "chat/chat.html",
            {"mensagens": [], "carregando": False, "erro": False},
            request=request,
        )
        self.assertIn('class="chat__messages"', html)
        self.assertIn('id="chat-form"', html)
        self.assertIn('for="chat-input"', html)
        self.assertIn('name="pergunta"', html)
        self.assertIn("csrfmiddlewaretoken", html)

    def test_bolhas_de_mensagem_usuario_e_assistente(self):
        """Mensagens renderizam bolhas com o papel de quem fala."""
        agora = datetime(2026, 11, 30, 14, 30)
        html = self.render(
            mensagens=[
                _mensagem("user", "Como funciona a devolução?", agora),
                _mensagem("assistant", "Você tem 30 dias.", agora),
            ]
        )
        self.assertIn("chat-bubble--user", html)
        self.assertIn("chat-bubble--assistant", html)
        self.assertIn("Como funciona a devolução?", html)
        self.assertIn("Você tem 30 dias.", html)

    def test_estado_de_carregamento(self):
        """O indicador de digitação aparece enquanto a resposta é gerada."""
        html = self.render(carregando=True)
        self.assertIn("chat__typing", html)
        self.assertIn("Nexus está digitando", html)

    def test_estado_de_erro_com_retry(self):
        """Falha de envio exibe alerta com opção de repetir (RNF)."""
        html = self.render(erro=True)
        self.assertIn('role="alert"', html)
        self.assertIn("Tentar novamente", html)

    def test_estado_sem_conhecimento_suficiente(self):
        """Aviso de insuficiência de conhecimento é destacado (RN04, US17)."""
        html = self.render(
            mensagens=[_mensagem("assistant", "Não encontrei...", insufficient=True)]
        )
        self.assertIn("chat-bubble--insufficient", html)

    def test_acessibilidade_area_de_mensagens(self):
        """A lista de mensagens anuncia novidades a leitores de tela."""
        html = self.render()
        self.assertIn('aria-live="polite"', html)


class ConversationListTemplateTestCase(SimpleTestCase):
    """Renderiza ``chat/conversation_list.html`` (US04)."""

    def render(self, **contexto):
        return render_to_string("chat/conversation_list.html", contexto)

    def test_lista_vazia(self):
        """Sem conversas, exibe mensagem orientando o usuário."""
        html = self.render(conversacoes=[])
        self.assertIn("Nenhuma conversa ainda", html)

    def test_lista_com_conversas(self):
        """Cada conversa vira um item com data (isoladas por usuário — RN05)."""
        conversa = SimpleNamespace(pk=7, created_at=datetime(2026, 11, 30, 9, 0))
        html = self.render(conversacoes=[conversa])
        self.assertIn("conversation-item", html)
        self.assertIn("Conversa #7", html)
        self.assertIn("30/11/2026", html)


class PartialTemplatesTestCase(SimpleTestCase):
    """Valida os partials usados pelo chat e futuras issues (#14)."""

    def test_bolha_renderiza_papel_e_conteudo(self):
        html = render_to_string(
            "partials/chat_bubble.html",
            {"mensagem": _mensagem("user", "Olá")},
        )
        self.assertIn("chat-bubble--user", html)
        self.assertIn("Olá", html)
        self.assertIn("Você", html)

    def test_indicador_de_digitacao(self):
        html = render_to_string("partials/chat_typing.html")
        self.assertIn("chat__typing-dot", html)

    def test_erro_com_botao_de_retry(self):
        html = render_to_string("partials/chat_error.html")
        self.assertIn("Tentar novamente", html)

    def test_sem_conhecimento_suficiente(self):
        html = render_to_string("partials/chat_insufficient.html")
        self.assertIn("chat-bubble--insufficient", html)
        self.assertIn("Não encontrei essa informação", html)
