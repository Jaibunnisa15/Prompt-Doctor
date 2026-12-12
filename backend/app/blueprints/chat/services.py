"""
Services Module for the Chat Blueprint.

Handles business logic for chat conversations, historical record persistence,
and integrates with Groq for generating AI assistant text responses.
"""

import os
import logging
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Type, TypeVar
from bson import ObjectId
from flask import current_app
from app.utils.mongo_client import get_mongo_client
from app.utils.groq_client import get_groq_client

logger = logging.getLogger(__name__)

T_Conv = TypeVar("T_Conv", bound="Conversation")
T_Msg = TypeVar("T_Msg", bound="Message")

# ==============================================================================
# CUSTOM EXCEPTIONS
# ==============================================================================

class ChatServiceError(Exception):
    """Base exception for all chat domain service layer execution anomalies."""
    pass

class ConversationNotFoundError(ChatServiceError):
    """Raised when a specified conversation thread cannot be located."""
    pass

class InvalidConversationError(ChatServiceError):
    """Raised when a request payload or conversation token fails security or format checks."""
    pass


# ==============================================================================
# DATACLASS DOMAIN MODELS
# ==============================================================================

@dataclass
class Conversation:
    """Represents a unique user chat session grouping sequence."""
    user_id: ObjectId
    title: str
    _id: Optional[ObjectId] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_bson(self) -> Dict[str, Any]:
        """Maps data structures to a native BSON dictionary for MongoDB persistence."""
        data = asdict(self)
        data.pop("_id", None)
        data["user_id"] = self.user_id
        data["created_at"] = self.created_at
        data["updated_at"] = self.updated_at
        return data

    @classmethod
    def from_bson(cls: Type[T_Conv], data: Dict[str, Any]) -> T_Conv:
        """Constructs an initialized domain data instance from a raw MongoDB document structure."""
        copied = data.copy()
        record_id = copied.pop("_id", None)
        
        # Guard timezone mappings
        for date_field in ["created_at", "updated_at"]:
            dt = copied.get(date_field, datetime.now(timezone.utc))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            copied[date_field] = dt

        if isinstance(copied.get("user_id"), str):
            copied["user_id"] = ObjectId(copied["user_id"])
            
        instance = cls(**copied)
        instance._id = record_id
        return instance

    def to_response_dict(self) -> Dict[str, Any]:
        """Serializes domain model properties into clean dictionary payloads for external API routes."""
        return {
            "conversation_id": str(self._id) if self._id else None,
            "user_id": str(self.user_id),
            "title": self.title,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


@dataclass
class Message:
    """Represents an individual message node exchange within a parent conversation context thread."""
    conversation_id: ObjectId
    role: str  # 'user' | 'assistant' | 'system'
    content: str
    _id: Optional[ObjectId] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_bson(self) -> Dict[str, Any]:
        """Maps structural parameters to a BSON dictionary compatible with MongoDB storage."""
        data = asdict(self)
        data.pop("_id", None)
        data["conversation_id"] = self.conversation_id
        data["timestamp"] = self.timestamp
        return data

    @classmethod
    def from_bson(cls: Type[T_Msg], data: Dict[str, Any]) -> T_Msg:
        """Transforms raw storage parameters into an active data structure instance model."""
        copied = data.copy()
        record_id = copied.pop("_id", None)
        
        ts = copied.get("timestamp", datetime.now(timezone.utc))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        copied["timestamp"] = ts

        if isinstance(copied.get("conversation_id"), str):
            copied["conversation_id"] = ObjectId(copied["conversation_id"])

        instance = cls(**copied)
        instance._id = record_id
        return instance

    def to_response_dict(self) -> Dict[str, Any]:
        """Extracts plain dictionary values designed for front-end interface consumption."""
        return {
            "message_id": str(self._id) if self._id else None,
            "conversation_id": str(self.conversation_id),
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat()
        }


# ==============================================================================
# MAIN CHAT BUSINESS LOGIC SERVICE LAYER
# ==============================================================================

class ChatService:
    """Orchestrates system interaction loops with the MongoDB collections and Groq APIs."""

    @classmethod
    def _get_db(cls) -> Any:
        """Dynamically loads database connection pools bound to active app configuration instances."""
        client = get_mongo_client()
        db_name = current_app.config.get("MONGO_DB_NAME", "prompt_doctor_pro")
        return client[db_name]

    @classmethod
    def _generate_ai_completion(cls, chat_history: List[Dict[str, str]]) -> str:
        """Issues analytical inference streams against target internal LLM endpoints."""
        try:
            groq_client = get_groq_client()
            system_payload = {
                "role": "system",
                "content": "You are Prompt Doctor Pro, an elite prompt-engineering assistant. Provide precise insights."
            }
            messages = [system_payload] + chat_history
            
            completion = groq_client.chat.completions.create(
                messages=messages,
                model="llama-3.3-70b-versatile",
                temperature=0.7
            )
            return completion.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq API cloud engine processing failure: {str(e)}", exc_info=True)
            raise ChatServiceError(f"Inference execution tracing failure: {str(e)}")

    @classmethod
    def create_new_message(cls, user_id_str: str, message_text: str) -> Dict[str, Any]:
        """
        Creates a new conversation thread from an initial incoming prompt.
        Generates corresponding AI replies and stores all transactional entities securely.
        """
        try:
            user_id = ObjectId(user_id_str)
        except Exception:
            raise InvalidConversationError("Malformed user verification identity segment: Invalid Hex shape.")

        db = cls._get_db()
        
        # Dynamic context matching logic creates a clean snapshot summary title
        generated_title = message_text[:40] + "..." if len(message_text) > 40 else message_text

        # 1. Persist the parent Conversation node structural object
        conversation_obj = Conversation(user_id=user_id, title=generated_title)
        result = db.chat_conversations.insert_one(
            conversation_obj.to_bson()
        )
        conversation_obj._id = result.inserted_id

        # 2. Persist inbound user chat segment data block
        user_msg_obj = Message(conversation_id=conversation_obj._id, role="user", content=message_text)
        result = db.chat_messages.insert_one(
            user_msg_obj.to_bson()
        )
        user_msg_obj._id = result.inserted_id

        # 3. Call the inference module
        history_payload = [{"role": "user", "content": message_text}]
        assistant_reply = cls._generate_ai_completion(history_payload)

        # 4. Save outbound AI assistant data block
        assistant_msg_obj = Message(conversation_id=conversation_obj._id, role="assistant", content=assistant_reply)
        result = db.chat_messages.insert_one(
            assistant_msg_obj.to_bson()
        )
        assistant_msg_obj._id = result.inserted_id

        return {
            "conversation": conversation_obj.to_response_dict(),
            "messages": [
                user_msg_obj.to_response_dict(),
                assistant_msg_obj.to_response_dict()
            ]
        }

    @classmethod
    def continue_conversation(cls, user_id_str: str, conversation_id_str: str, message_text: str) -> Dict[str, Any]:
        """Appends fresh conversational exchanges onto historical tracking context maps."""
        try:
            user_id = ObjectId(user_id_str)
            conversation_id = ObjectId(conversation_id_str)
        except Exception:
            raise InvalidConversationError("Invalid payload parameters: Malformed Hex ID sequence format passed.")

        db = cls._get_db()

        # Secure query verification guarantees workspace domain isolation limits
        conv_doc = db.chat_conversations.find_one({"_id": conversation_id, "user_id": user_id})
        if not conv_doc:
            raise ConversationNotFoundError(f"Active conversation not found for ID context profile: {conversation_id_str}")

        # Extract context messages to populate back-history arrays
        cursor = db.chat_messages.find({"conversation_id": conversation_id}).sort("timestamp", 1)
        history_instances = [Message.from_bson(doc) for doc in cursor]

        # Construct payload data structures for Groq API ingestion engine
        llm_history_context = [{"role": msg.role, "content": msg.content} for msg in history_instances]
        llm_history_context.append({"role": "user", "content": message_text})

        # 1. Log inbound data transaction records
        user_msg_obj = Message(conversation_id=conversation_id, role="user", content=message_text)
        result = db.chat_messages.insert_one(
            user_msg_obj.to_bson()
        )
        user_msg_obj._id = result.inserted_id

        # 2. Query target contextual solution models
        assistant_reply = cls._generate_ai_completion(llm_history_context)

        # 3. Commit the structural system responses
        assistant_msg_obj = Message(conversation_id=conversation_id, role="assistant", content=assistant_reply)
        result = db.chat_messages.insert_one(
            assistant_msg_obj.to_bson()
        )
        assistant_msg_obj._id = result.inserted_id

        # Update the session modification timestamp
        current_time = datetime.now(timezone.utc)
        db.chat_conversations.update_one(
            {"_id": conversation_id},
            {"$set": {"updated_at": current_time}}
        )

        return {
            "message": user_msg_obj.to_response_dict(),
            "assistant_reply": assistant_msg_obj.to_response_dict()
        }

    @classmethod
    def get_user_history(cls, user_id_str: str, limit: int = 20, skip: int = 0) -> List[Dict[str, Any]]:
        """Returns all historical tracking records assigned to a target user identification."""
        try:
            user_id = ObjectId(user_id_str)
        except Exception:
            raise InvalidConversationError("The security user context token shape has an invalid format.")

        db = cls._get_db()
        cursor = db.chat_conversations.find({"user_id": user_id}).sort("updated_at", -1).skip(skip).limit(limit)
        
        return [Conversation.from_bson(doc).to_response_dict() for doc in cursor]

    @classmethod
    def get_conversation_by_id(cls, user_id_str: str, conversation_id_str: str) -> Dict[str, Any]:
        """Fetches full metadata blocks along with structural chat history messages."""
        try:
            user_id = ObjectId(user_id_str)
            conversation_id = ObjectId(conversation_id_str)
        except Exception:
            raise InvalidConversationError("Requested verification sequences present invalid Hex parameters.")

        db = cls._get_db()
        conv_doc = db.chat_conversations.find_one({"_id": conversation_id, "user_id": user_id})
        if not conv_doc:
            raise ConversationNotFoundError(f"Requested conversation channel mapping does not exist: {conversation_id_str}")

        conversation_obj = Conversation.from_bson(conv_doc)

        # Retrieve structural timeline text elements associated with the verified parent sequence
        msg_cursor = db.chat_messages.find({"conversation_id": conversation_id}).sort("timestamp", 1)
        messages_list = [Message.from_bson(doc).to_response_dict() for doc in msg_cursor]

        return {
            "conversation": conversation_obj.to_response_dict(),
            "messages": messages_list
        }

    @classmethod
    def delete_conversation_by_id(cls, user_id_str: str, conversation_id_str: str) -> None:
        """Removes conversation histories along with structural sub-messages."""
        try:
            user_id = ObjectId(user_id_str)
            conversation_id = ObjectId(conversation_id_str)
        except Exception:
            raise InvalidConversationError("Target data transformation identities present invalid Hex configurations.")

        db = cls._get_db()
        
        # Verify ownership access targets explicitly before processing delete commands
        conv_doc = db.chat_conversations.find_one({"_id": conversation_id, "user_id": user_id})
        if not conv_doc:
            raise ConversationNotFoundError(f"Record deletion canceled: Targeting file context does not exist: {conversation_id_str}")

        # Execute cascading purges across associated transactional collection maps
        db.chat_messages.delete_many({"conversation_id": conversation_id})
        db.chat_conversations.delete_one({"_id": conversation_id})
        
        logger.info(f"Successfully purged conversation session thread structure reference ID: {conversation_id_str}")