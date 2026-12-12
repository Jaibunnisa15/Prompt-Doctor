"""
User Model Module for Prompt Doctor Pro.

This module implements a production-ready, type-hinted User model using Python's
dataclass architecture. It integrates seamlessly with PyMongo, Flask-JWT-Extended,
and Flask-Bcrypt, providing robust security, validation, CRUD operations, and
lifecycle management helpers.
"""

import logging
import re
from dataclasses import dataclass, field, fields
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Type, TypeVar, Union
from bson import ObjectId
from flask import current_app
from app.extensions import bcrypt
from app.utils.mongo_client import get_mongo_client

# Setup logger for production observability
logger = logging.getLogger(__name__)

# Type variable for self-referential class methods
U = TypeVar("U", bound="User")


# ==============================================================================
# CUSTOM EXCEPTIONS
# ==============================================================================

class UserModelError(Exception):
    """Base exception for all User model operations."""
    pass


class UserNotFoundError(UserModelError):
    """Raised when a requested user does not exist in the database."""
    pass


class InvalidUserIdError(UserModelError):
    """Raised when an invalid or malformed User ID is encountered."""
    pass


class UserSaveError(UserModelError):
    """Raised when a save, insert, or update database operation fails."""
    pass


# ==============================================================================
# USER MODEL DATACLASS
# ==============================================================================

@dataclass
class User:
    """
    Represents a user account in the Prompt Doctor Pro ecosystem.
    
    Includes authentication fields, role-based access tokens, platform metrics,
    and profile information metadata.
    """
    email: str
    username: str
    password_hash: str
    full_name: str = ""
    
    # Internal identity and lifecycle controls
    _id: Optional[ObjectId] = None
    role: str = "user"
    status: str = "active"
    email_verified: bool = False
    
    # Brute-force protection and tokens
    login_attempts: int = 0
    locked_until: Optional[datetime] = None
    refresh_token_jti: Optional[str] = None
    
    # Audit tracking
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_login: Optional[datetime] = None
    
    # Extensible customer/profile payload mapping
    profile: Dict[str, Any] = field(default_factory=dict)

    # Validated Constants for Domain Rules
    VALID_ROLES = {"user", "premium", "admin"}
    VALID_STATUSES = {"active", "suspended", "pending"}

    def __post_init__(self) -> None:
        """Runs baseline domain validations directly after initialization."""
        self.email = self._normalize_email(self.email)
        self.validate_role(self.role)
        self.validate_status(self.status)

    # ==============================================================================
    # VALIDATION HELPERS
    # ==============================================================================
    @staticmethod
    def _normalize_email(email: str) -> str:
        if not email or not isinstance(email, str):
            raise UserModelError("Email must be a valid string.")

        email = email.strip().lower()

        pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

        if not re.match(pattern, email):
            raise UserModelError("Invalid email format.")
        return email

    @staticmethod
    def validate_email(email: str) -> bool:
        try:
            User._normalize_email(email)
            return True
        except Exception:
            return False

    @staticmethod
    def validate_password_strength(password: str) -> tuple[bool, str]:
        """
        Validates password strength against platform policy and returns a
        tuple of (is_valid, message). The message is empty on success or
        contains a human-friendly failure reason.
        """
        if not password or not isinstance(password, str):
            return False, "Password must be a non-empty string."

        # Minimum length
        if len(password) < 8:
            return False, "Password must be at least 8 characters long."

        # Require lowercase, uppercase, digit, and special character
        checks = [
            (r"[a-z]", "one lowercase letter"),
            (r"[A-Z]", "one uppercase letter"),
            (r"[0-9]", "one digit"),
            (r"[^A-Za-z0-9]", "one special character"),
        ]

        missing = [desc for pattern, desc in checks if not re.search(pattern, password)]
        if missing:
            return False, f"Password must include at least {', '.join(missing)}."

        return True, ""
    
    @classmethod
    def validate_role(cls, role: str) -> None:
        """Validates whether the provided role is registered within the platform system."""
        if role not in cls.VALID_ROLES:
            raise UserModelError(f"Invalid role '{role}'. Allowed: {cls.VALID_ROLES}")

    @classmethod
    def validate_status(cls, status: str) -> None:
        """Validates whether the provided account status is accepted."""
        if status not in cls.VALID_STATUSES:
            raise UserModelError(f"Invalid status '{status}'. Allowed: {cls.VALID_STATUSES}")

    @classmethod
    def validate_object_id(cls, user_id: Union[str, ObjectId]) -> ObjectId:
        """Forces string translation checks to output valid BSON ObjectIds."""
        if isinstance(user_id, ObjectId):
            return user_id
        try:
            return ObjectId(str(user_id))
        except Exception as e:
            raise InvalidUserIdError(f"Provided ID string is not a valid Hex ObjectId format: {e}")

    # ==============================================================================
    # DOMAIN PROPERTIES
    # ==============================================================================

    @property
    def is_admin(self) -> bool:
        """Checks if user has system administrative permissions."""
        return self.role == "admin"

    @property
    def is_premium(self) -> bool:
        """Checks if user has platform premium clearance."""
        return self.role == "premium"

    @property
    def is_active(self) -> bool:
        """Verifies if the account status is active."""
        return self.status == "active"

    @property
    def is_suspended(self) -> bool:
        """Verifies if the account has been blocked or suspended by administration."""
        return self.status == "suspended"

    @property
    def is_pending(self) -> bool:
        """Verifies if the account is in a pending verification state."""
        return self.status == "pending"

    # ==============================================================================
    # PASSWORD PROTECTION MECHANISMS
    # ==============================================================================

    def set_password(self, password: str) -> None:
        """
        Validates minimum complexity guidelines, generates a cryptographic hash, 
        and updates the instance state.
        """
        if not password or len(password) < 8:
            raise UserModelError("Password policy failure: Passwords must contain at least 8 characters.")
        self.password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
        self.updated_at = datetime.now(timezone.utc)

    def check_password(self, password: str) -> bool:
        """Securely verifies a candidate password string against the configured profile hash."""
        if not self.password_hash:
            return False
        return bcrypt.check_password_hash(self.password_hash, password)

    # ==============================================================================
    # JWT EXTENDED COMPATIBILITY HOOKS
    # ==============================================================================

    def get_jwt_subject(self) -> str:
        """
        Extracts the unique identifying subject string used directly by
        Flask-JWT-Extended identity claims.
        """
        if not self._id:
            raise UserModelError("Cannot fetch JWT subject for un-persisted models missing ObjectId.")
        return str(self._id)

    @classmethod
    def from_jwt_identity(cls: Type[U], identity: str) -> Optional[U]:
        """
        Callback handler designed to reconstruct full User context models 
        directly out of basic JWT parsed identity strings.
        """
        try:
            return cls.get_by_id(identity)
        except Exception as e:
            logger.error(f"Failed decoding identity subject value '{identity}' back to User model instance: {e}")
            return None

    # ==============================================================================
    # SECURITY HELPERS (BRUTE FORCE CONTROL)
    # ==============================================================================

    def record_login(self) -> None:
        """
        Updates tracking attributes upon a successful authentication event.
        Resets security throttles and updates the login history timestamp.
        """
        self.last_login = datetime.now(timezone.utc)
        self.login_attempts = 0
        self.locked_until = None
        self.save()
        logger.info(f"Successful login recorded for user tracking ID: {self._id}")

    def record_failed_login(self, max_attempts: int = 5, lock_duration_seconds: int = 900) -> None:
        """Increments failed execution loops and conditionally appends temporary lockouts."""
        self.login_attempts += 1
        if self.login_attempts >= max_attempts:
            self.locked_until = datetime.fromtimestamp(
                datetime.now(timezone.utc).timestamp() + lock_duration_seconds, 
                tz=timezone.utc
            )
            logger.warning(f"User identity account target context [Email: {self.email}] has been locked out until {self.locked_until.isoformat()}.")
        self.save()

    def reset_login_attempts(self) -> None:
        """Wipes out authentication failures and unlocks expiration timers upon success loops."""
        if self.login_attempts > 0 or self.locked_until is not None:
            self.login_attempts = 0
            self.locked_until = None
            self.save()

    def is_locked(self) -> bool:
        """Evaluates whether current timestamps remain trapped inside an active locking window."""
        if self.locked_until:
            now = datetime.now(timezone.utc)
            if self.locked_until.tzinfo is None:
                self.locked_until = self.locked_until.replace(tzinfo=timezone.utc)
                
            if now < self.locked_until:
                return True
            # Lock duration expired naturally
            self.login_attempts = 0
            self.locked_until = None
            self.save()
        return False

    # ==============================================================================
    # SERIALIZATION / MARSHALING
    # ==============================================================================

    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """
        Marshals data structures out into safe serializable mapping matrices for API consumers.
        Converts ObjectId and datetime objects to strings.
        """
        data: Dict[str, Any] = {}
        for f in fields(self):
            val = getattr(self, f.name)
            
            if f.name == "_id":
                if val is not None:
                    data["_id"] = str(val)
                continue
                
            if isinstance(val, datetime):
                if val.tzinfo is None:
                    val = val.replace(tzinfo=timezone.utc)
                data[f.name] = val.isoformat()
            else:
                data[f.name] = val

        if not include_sensitive:
            data.pop("password_hash", None)
            data.pop("refresh_token_jti", None)
            
        return data

    def to_bson(self) -> Dict[str, Any]:
        """
        Marshals data structures specifically for MongoDB persistence storage.
        Preserves native, timezone-aware datetime objects for indexing and querying performance.
        Strips internal _id to avoid immutable field modification errors during updates.
        """
        data: Dict[str, Any] = {}
        for f in fields(self):
            if f.name == "_id":
                continue  # Database CRUD methods manage identity indexing keys explicitly
                
            val = getattr(self, f.name)
            if isinstance(val, datetime):
                if val.tzinfo is None:
                    val = val.replace(tzinfo=timezone.utc)
                data[f.name] = val
            else:
                data[f.name] = val
                
        return data

    @classmethod
    def from_dict(cls: Type[U], data: Dict[str, Any]) -> U:
        """
        Parses untrusted mapping inputs from MongoDB to construct type-safe
        User objects. Supports loading both ISO strings and native datetime objects.
        """
        if not data:
            raise UserModelError("Cannot build User payload from empty dictionary object maps.")
            
        copied = data.copy()
        
        if "_id" in copied and copied["_id"] is not None:
            copied["_id"] = cls.validate_object_id(copied["_id"])
            
        for timestamp_field in ["created_at", "updated_at", "locked_until", "last_login"]:
            raw_time = copied.get(timestamp_field)
            if raw_time and isinstance(raw_time, str):
                try:
                    cleaned_time = raw_time.replace("Z", "+00:00")
                    copied[timestamp_field] = datetime.fromisoformat(cleaned_time)
                except ValueError as e:
                    logger.error(f"Failed parsing Datetime field string value: {e}")
                    copied[timestamp_field] = datetime.now(timezone.utc)
            elif raw_time and isinstance(raw_time, datetime):
                if raw_time.tzinfo is None:
                    copied[timestamp_field] = raw_time.replace(tzinfo=timezone.utc)

        allowed_keys = {f.name for f in fields(cls)}
        init_args = {k: v for k, v in copied.items() if k in allowed_keys}
        
        return cls(**init_args)

    # ==============================================================================
    # MONGODB PERSISTENCE LAYER CRUD METHODS
    # ==============================================================================

    @classmethod
    def _get_collection(cls) -> Any:
        """Helper to safely fetch the lazy MongoDB active tracking reference pointer connection."""
        client = get_mongo_client()
        db_name = current_app.config.get("MONGO_DB_NAME", "prompt_doctor_pro")
        return client[db_name].users

    @classmethod
    def create_user(cls: Type[U], email: str, username: str, password: str, **kwargs: Any) -> U:
        """
        Initializes, hashes, validates, and persists a brand-new user record in the database.
        """
        normalized_email = cls._normalize_email(email)
        collection = cls._get_collection()
        
        if collection.find_one({"email": normalized_email}):
            raise UserSaveError("Account registration failed. The requested email address is already taken.")
        if collection.find_one({"username": username}):
            raise UserSaveError("Account registration failed. The requested username is already taken.")

        instance = cls(
            email=normalized_email,
            username=username,
            password_hash="",
            **kwargs
        )
        instance.set_password(password)
        
        # Persist native BSON datetimes using to_bson()
        record_payload = instance.to_bson()
        
        try:
            result = collection.insert_one(record_payload)
            instance._id = result.inserted_id
            logger.info(f"Successfully generated new profile document within persistence backend storage nodes: {instance._id}")
            return instance
        except Exception as e:
            logger.error(f"Failed executing low-level user write loop mapping tasks: {e}")
            raise UserSaveError(f"Database write engine execution failure occurred: {e}")

    def save(self) -> None:
        """
        Persists changes to the current model instance to MongoDB.
        Fails dynamically if the instance record has no active identity binding.
        """
        if not self._id:
            raise UserSaveError("Update transaction rejected. Call create_user to persist new accounts.")
            
        self.updated_at = datetime.now(timezone.utc)
        collection = self._get_collection()
        
        # Pull payload with native datetimes
        payload = self.to_bson()
        
        try:
            result = collection.update_one({"_id": self._id}, {"$set": payload})
            if result.matched_count == 0:
                raise UserNotFoundError(f"Target object profile reference matching update criteria not found: {self._id}")
            logger.debug(f"Successfully updated document updates across profile tracking references matching identifier: {self._id}")
        except UserModelError:
            raise
        except Exception as e:
            logger.error(f"Failed saving state tracking variables back to operational data layers: {e}")
            raise UserSaveError(f"Database sync operation encountered unexpected system pipeline errors: {e}")

    def delete(self) -> None:
        """Permanently removes this user record from the underlying database collection."""
        if not self._id:
            raise UserSaveError("Cannot execute data collection deletion queries against un-persisted transient instances.")
        collection = self._get_collection()
        try:
            result = collection.delete_one({"_id": self._id})
            if result.deleted_count == 0:
                raise UserNotFoundError(f"Target row entity lookup missing on active system parameters data deletion requests: {self._id}")
            logger.info(f"Successfully scrubbed profile tracking matrix configuration metrics on record target index: {self._id}")
            self._id = None
        except UserModelError:
            raise
        except Exception as e:
            logger.error(f"Failed cascading targeted deletion query routines through persistence engine arrays: {e}")
            raise UserSaveError(f"Database engine execution anomaly detected during entity deletion loops: {e}")

    # ==============================================================================
    # PERSISTENT QUERY CAPABILITIES
    # ==============================================================================

    @classmethod
    def get_by_id(cls: Type[U], user_id: Union[str, ObjectId]) -> U:
        """Fetches a User instance by its unique MongoDB ObjectId."""
        oid = cls.validate_object_id(user_id)
        doc = cls._get_collection().find_one({"_id": oid})
        if not doc:
            raise UserNotFoundError(f"No user account matches target lookup identifier: {str(oid)}")
        return cls.from_dict(doc)

    @classmethod
    def get_by_email(cls: Type[U], email: str) -> U:
        """Fetches a User instance by their normalized email address."""
        normalized = cls._normalize_email(email)
        doc = cls._get_collection().find_one({"email": normalized})
        if not doc:
            raise UserNotFoundError(f"No user account matches targeted structural lookup email parameters: {email}")
        return cls.from_dict(doc)

    @classmethod
    def get_by_username(cls: Type[U], username: str) -> U:
        """Fetches a User instance by their unique username."""
        if not username:
            raise UserModelError("Username search query parameters cannot arrive null or empty.")
        doc = cls._get_collection().find_one({"username": username})
        if not doc:
            raise UserNotFoundError(f"No user account matches targeted structural lookup username parameters: {username}")
        return cls.from_dict(doc)

    # ==============================================================================
    # ADMINISTRATIVE / AUTH LIFECYCLE SHORTCUTS
    # ==============================================================================

    def update_password(self, new_password: str) -> None:
        """Atomically modifies account password parameters, processing state changes downstream."""
        self.set_password(new_password)
        self.save()
        logger.info(f"Updated authentication credential parameters targeting user resource reference: {self._id}")

    def update_role(self, new_role: str) -> None:
        """Updates access permissions across system control boundaries."""
        self.validate_role(new_role)
        self.role = new_role
        self.save()
        logger.info(f"Administrative privilege transition updated successfully target identity framework: {self._id} to {new_role}")

    def activate(self) -> None:
        """Brings an account profile back into active runtime tracking loops."""
        self.status = "active"
        self.save()
        logger.info(f"Administrative validation status reset changed to active tracking states on: {self._id}")

    def deactivate(self) -> None:
        """Places account profiles into suspended system tracking states."""
        self.status = "suspended"
        self.save()
        logger.warning(f"Administrative context state update loop triggered account suspension on user trace sequence ID: {self._id}")