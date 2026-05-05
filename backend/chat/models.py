from django.db import models
from django.conf import settings


class ChatMessage(models.Model):
    """
    빌라 거주자 단톡방 메시지.
    실제 운영 시 WebSocket(Django Channels)으로 실시간 전송하지만,
    데모는 폴링(2초마다 GET) 방식으로 구현.
    """
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='chat_messages'
    )
    content = models.TextField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.author.username}: {self.content[:30]}"
