"""Middleware for checking chat membership."""
import time
from typing import Any, Awaitable, Callable, Dict

from aiogram import Bot
from aiogram.dispatcher.middlewares.base import BaseMiddleware
from aiogram.types import Message, CallbackQuery, Update

from ..common.constants import MAIN_CHAT_ID
from ..common.logger import logger


class ChatMemberMiddleware(BaseMiddleware):
    """Middleware to check if user is a member of the main chat."""
    
    def __init__(self, bot: Bot):
        """Initialize the middleware with bot instance and cache."""
        super().__init__()
        self.bot = bot
        # Cache: {user_id: (timestamp, is_member)}
        self._cache: Dict[int, tuple[float, bool]] = {}
        self._cache_ttl = 300  # 5 minutes in seconds
    
    def _is_cache_valid(self, user_id: int) -> bool:
        """Check if cache entry is still valid."""
        if user_id not in self._cache:
            return False
        
        timestamp, _ = self._cache[user_id]
        return (time.time() - timestamp) < self._cache_ttl
    
    def _get_cached_status(self, user_id: int) -> bool | None:
        """Get cached membership status. Returns None if not cached or expired."""
        if not self._is_cache_valid(user_id):
            return None
        
        _, is_member = self._cache[user_id]
        return is_member
    
    def _set_cached_status(self, user_id: int, is_member: bool) -> None:
        """Cache membership status."""
        self._cache[user_id] = (time.time(), is_member)
    
    async def _check_membership(self, user_id: int) -> bool:
        """Check if user is a member of the main chat."""
        # Check cache first
        cached_status = self._get_cached_status(user_id)
        if cached_status is not None:
            logger.debug(f"ChatMemberMiddleware: Using cached status for user {user_id}: {cached_status}")
            return cached_status
        
        # If MAIN_CHAT_ID is not configured, allow access
        if not MAIN_CHAT_ID:
            logger.warning("ChatMemberMiddleware: MAIN_CHAT_ID not configured, allowing access")
            return True
        
        try:
            member = await self.bot.get_chat_member(chat_id=MAIN_CHAT_ID, user_id=user_id)
            status = member.status
            
            # User is considered "own" if status is member, administrator, or creator
            is_member = status in ("member", "administrator", "creator")
            
            # Cache the result
            self._set_cached_status(user_id, is_member)
            
            logger.info(f"ChatMemberMiddleware: User {user_id} has status '{status}' in chat {MAIN_CHAT_ID}, is_member={is_member}")
            return is_member
            
        except Exception as e:
            error_msg = str(e)
            # Handle specific "chat not found" error
            if "chat not found" in error_msg.lower():
                logger.warning(f"ChatMemberMiddleware: Chat {MAIN_CHAT_ID} not found or bot is not a member. Access denied.")
                return False            
            else:
                logger.error(f"ChatMemberMiddleware: Error checking membership for user {user_id}: {e}")
            # On error, allow access to avoid blocking users due to API issues
            return True
    
    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any],
    ) -> Any:
        """Process the event and check membership."""
        # Skip check if MAIN_CHAT_ID is not configured
        if not MAIN_CHAT_ID:
            return await handler(event, data)
        
        # Get chat type
        chat_type = None
        if isinstance(event, Message):
            chat_type = event.chat.type
        elif isinstance(event, CallbackQuery) and event.message:
            chat_type = event.message.chat.type
        
        # Skip check if message is from the main chat itself
        if chat_type in ("group", "supergroup"):
            chat_id = None
            if isinstance(event, Message):
                chat_id = event.chat.id
            elif isinstance(event, CallbackQuery) and event.message:
                chat_id = event.message.chat.id
            
            if chat_id == MAIN_CHAT_ID:
                logger.debug(f"ChatMemberMiddleware: Message from main chat, skipping check")
                return await handler(event, data)
        
        # Only check membership for private chats
        if chat_type == "private":
            user_id = None
            if isinstance(event, Message) and event.from_user:
                user_id = event.from_user.id
            elif isinstance(event, CallbackQuery) and event.from_user:
                user_id = event.from_user.id
            
            if user_id:
                is_member = await self._check_membership(user_id)
                
                if not is_member:
                    # Send access denied message
                    access_denied_msg = "Доступ разрешен только участникам основного чата. Проверьте, что вы присоединились к основному чату и попробуйте снова. Если вы добавились в основной чат недавно, подождите несколько минут и попробуйте снова."
                    
                    if isinstance(event, Message):
                        await event.answer(access_denied_msg)
                    elif isinstance(event, CallbackQuery):
                        await event.answer(access_denied_msg, show_alert=True)
                    
                    logger.info(f"ChatMemberMiddleware: Access denied for user {user_id}")
                    return
        
        # Allow the event to proceed
        return await handler(event, data)