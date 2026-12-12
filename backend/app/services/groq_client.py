"""
Groq Client Service Module
Production-ready Groq API integration with session reuse, retry logic,
exponential backoff, timeout handling, and token usage tracking.
Flask-compatible singleton pattern.
"""

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union, Tuple
from functools import wraps

import requests
from flask import current_app

logger = logging.getLogger(__name__)

# ============================================================================
# CUSTOM EXCEPTIONS
# ============================================================================

class GroqClientError(Exception):
    """Base exception for Groq client operations."""
    pass


class GroqAPIError(GroqClientError):
    """Raised when Groq API returns an error response."""
    
    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response_body: Optional[Dict] = None,
        request_id: Optional[str] = None
    ):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body or {}
        self.request_id = request_id


class GroqTimeoutError(GroqClientError):
    """Raised when request exceeds timeout threshold."""
    pass


class GroqRateLimitError(GroqAPIError):
    """Raised when rate limit is exceeded."""
    pass


class GroqAuthenticationError(GroqAPIError):
    """Raised when API key is invalid or missing."""
    pass


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class TokenUsage:
    """Tracks token consumption for a single request."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    
    def to_dict(self) -> Dict[str, int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens
        }


@dataclass
class ChatCompletionResponse:
    """Structured response from chat completion."""
    content: str
    model: str
    usage: TokenUsage
    finish_reason: Optional[str] = None
    response_time_ms: float = 0.0
    request_id: Optional[str] = None
    created_at: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "model": self.model,
            "usage": self.usage.to_dict(),
            "finish_reason": self.finish_reason,
            "response_time_ms": self.response_time_ms,
            "request_id": self.request_id,
            "created_at": self.created_at
        }


@dataclass
class GroqHealthStatus:
    """Health check status for Groq API."""
    status: str  # "healthy", "degraded", "unavailable"
    latency_ms: float = 0.0
    api_version: Optional[str] = None
    error_message: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "latency_ms": self.latency_ms,
            "api_version": self.api_version,
            "error_message": self.error_message,
            "timestamp": self.timestamp
        }


# ============================================================================
# RETRY DECORATOR
# ============================================================================

def retry_with_exponential_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    retryable_status_codes: Tuple[int, ...] = (429, 500, 502, 503, 504)
):
    """
    Decorator for retrying operations with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries in seconds
        exponential_base: Base for exponential calculation
        retryable_status_codes: HTTP status codes that trigger retry
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                    
                except GroqAPIError as e:
                    last_exception = e
                    
                    # Don't retry on auth errors or client errors (4xx except 429)
                    if e.status_code and e.status_code not in retryable_status_codes:
                        raise
                    
                    # Don't retry on last attempt
                    if attempt >= max_retries:
                        logger.error(
                            f"Max retries ({max_retries}) exceeded for {func.__name__}. "
                            f"Last error: {str(e)}"
                        )
                        raise
                    
                    # Calculate delay with exponential backoff and jitter
                    delay = min(
                        base_delay * (exponential_base ** attempt),
                        max_delay
                    )
                    
                    logger.warning(
                        f"Attempt {attempt + 1}/{max_retries + 1} failed for {func.__name__}: "
                        f"{str(e)}. Retrying in {delay:.2f}s..."
                    )
                    time.sleep(delay)
                    
                except (GroqTimeoutError, requests.Timeout) as e:
                    last_exception = e
                    
                    if attempt >= max_retries:
                        logger.error(
                            f"Max retries ({max_retries}) exceeded for {func.__name__} "
                            f"due to timeout."
                        )
                        raise
                    
                    delay = min(
                        base_delay * (exponential_base ** attempt),
                        max_delay
                    )
                    
                    logger.warning(
                        f"Timeout on attempt {attempt + 1}/{max_retries + 1} for "
                        f"{func.__name__}. Retrying in {delay:.2f}s..."
                    )
                    time.sleep(delay)
            
            # Should not reach here, but just in case
            if last_exception:
                raise last_exception
            
            return None  # pragma: no cover
        
        return wrapper
    return decorator


# ============================================================================
# GROQ CLIENT CLASS
# ============================================================================

class GroqClient:
    """
    Production-ready Groq API client with session reuse, retry logic,
    and comprehensive error handling.
    """
    
    BASE_URL = "https://api.groq.com/openai/v1"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        default_model: str = "qwen/qwen3.8-27b",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        request_timeout: float = 30.0,
        max_retries: int = 3
    ):
        """
        Initialize Groq client.
        
        Args:
            api_key: Groq API key (falls back to current_app.config)
            default_model: Default model for completions
            max_tokens: Maximum tokens per request
            temperature: Sampling temperature
            request_timeout: Request timeout in seconds
            max_retries: Maximum retry attempts
        """
        self._api_key = api_key
        self._default_model = default_model
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._request_timeout = request_timeout
        self._max_retries = max_retries
        
        # Reusable session for connection pooling
        self._session: Optional[requests.Session] = None
        
        # Token usage tracking
        self._total_tokens_used = 0
        self._total_requests = 0
        self._total_errors = 0
    
    def _get_api_key(self) -> str:
        """Get API key from config or constructor."""
        if self._api_key:
            return self._api_key
        
        try:
            key = current_app.config.get("GROQ_API_KEY")
            if not key:
                raise GroqAuthenticationError(
                    "GROQ_API_KEY not configured. Set it in app.config or environment."
                )
            return key
        except RuntimeError:
            # Outside Flask context
            if not self._api_key:
                raise GroqAuthenticationError(
                    "GROQ_API_KEY required but not provided and not in Flask context."
                )
            return self._api_key
    
    def _get_session(self) -> requests.Session:
        """Get or create reusable requests session."""
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update({
                "Authorization": f"Bearer {self._get_api_key()}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            })
            # Connection pooling settings
            adapter = requests.adapters.HTTPAdapter(
                pool_connections=10,
                pool_maxsize=20,
                max_retries=0  # We handle retries manually
            )
            self._session.mount("https://", adapter)
            self._session.mount("http://", adapter)
        
        return self._session
    
    def _get_config(self, key: str, default: Any = None) -> Any:
        """Safely get config value from Flask or fall back to defaults."""
        try:
            return current_app.config.get(key, default)
        except RuntimeError:
            return getattr(self, f"_{key.lower().replace('groq_', '')}", default)
    
    def _parse_error_response(self, response: requests.Response) -> Tuple[str, Optional[Dict], Optional[str]]:
        """Parse error details from API response."""
        try:
            body = response.json()
            error_msg = body.get("error", {}).get("message", f"HTTP {response.status_code}")
            request_id = body.get("error", {}).get("request_id") or response.headers.get("x-request-id")
        except (json.JSONDecodeError, ValueError):
            error_msg = f"HTTP {response.status_code}: {response.text[:200]}"
            body = None
            request_id = response.headers.get("x-request-id")
        
        return error_msg, body, request_id
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        payload: Optional[Dict] = None,
        timeout: Optional[float] = None
    ) -> requests.Response:
        """
        Make HTTP request with timeout and error handling.
        
        Args:
            method: HTTP method
            endpoint: API endpoint (relative to BASE_URL)
            payload: Request body
            timeout: Override default timeout
            
        Returns:
            Response object
            
        Raises:
            GroqTimeoutError: On timeout
            GroqAPIError: On API errors
            GroqAuthenticationError: On auth failures
            GroqRateLimitError: On rate limiting
        """
        session = self._get_session()
        url = f"{self.BASE_URL}/{endpoint.lstrip('/')}"
        timeout = timeout or self._request_timeout
        
        try:
            start_time = time.time()
            
            if method.upper() == "GET":
                response = session.get(url, timeout=timeout)
            else:
                response = session.post(url, json=payload, timeout=timeout)
            
            elapsed_ms = (time.time() - start_time) * 1000
            
            # Handle specific status codes
            if response.status_code == 401:
                error_msg, body, req_id = self._parse_error_response(response)
                raise GroqAuthenticationError(error_msg, 401, body, req_id)
            
            if response.status_code == 429:
                error_msg, body, req_id = self._parse_error_response(response)
                retry_after = int(response.headers.get("retry-after", 60))
                logger.warning(f"Rate limited. Retry after: {retry_after}s")
                raise GroqRateLimitError(
                    f"Rate limit exceeded. Retry after {retry_after}s.",
                    429, body, req_id
                )
            
            if response.status_code >= 400:
                error_msg, body, req_id = self._parse_error_response(response)
                raise GroqAPIError(error_msg, response.status_code, body, req_id)
            
            self._total_requests += 1
            logger.debug(f"Request to {endpoint} completed in {elapsed_ms:.2f}ms")
            
            return response
            
        except requests.Timeout:
            self._total_errors += 1
            raise GroqTimeoutError(
                f"Request to {endpoint} timed out after {timeout}s"
            )
        
        except requests.ConnectionError as e:
            self._total_errors += 1
            raise GroqAPIError(
                f"Connection error: {str(e)}",
                status_code=None
            )
        
        except requests.RequestException as e:
            self._total_errors += 1
            raise GroqAPIError(
                f"Request failed: {str(e)}",
                status_code=None
            )
    
    @retry_with_exponential_backoff(max_retries=3, base_delay=1.0)
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[float] = None,
        response_format: Optional[Dict[str, str]] = None
    ) -> ChatCompletionResponse:
        """
        Send chat completion request to Groq API.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model override (defaults to config)
            temperature: Temperature override
            max_tokens: Max tokens override
            timeout: Request timeout override
            response_format: Optional response format specification
            
        Returns:
            ChatCompletionResponse with content and usage stats
            
        Raises:
            GroqAPIError: On API errors
            GroqTimeoutError: On timeout
        """
        payload = {
            "model": model or self._get_config("GROQ_DEFAULT_MODEL", self._default_model),
            "messages": messages,
            "temperature": temperature or self._get_config("GROQ_TEMPERATURE", self._temperature),
            "max_tokens": max_tokens or self._get_config("GROQ_MAX_TOKENS", self._max_tokens)
        }
        
        if response_format:
            payload["response_format"] = response_format
        
        start_time = time.time()
        
        response = self._make_request("POST", "chat/completions", payload, timeout)
        
        response_data = response.json()
        elapsed_ms = (time.time() - start_time) * 1000
        
        # Extract usage
        usage_data = response_data.get("usage", {})
        usage = TokenUsage(
            prompt_tokens=usage_data.get("prompt_tokens", 0),
            completion_tokens=usage_data.get("completion_tokens", 0),
            total_tokens=usage_data.get("total_tokens", 0)
        )
        
        self._total_tokens_used += usage.total_tokens
        
        # Extract content
        choices = response_data.get("choices", [])
        content = ""
        finish_reason = None
        
        if choices:
            first_choice = choices[0]
            message = first_choice.get("message", {})
            content = message.get("content", "")
            finish_reason = first_choice.get("finish_reason")
        
        return ChatCompletionResponse(
            content=content,
            model=response_data.get("model", payload["model"]),
            usage=usage,
            finish_reason=finish_reason,
            response_time_ms=elapsed_ms,
            request_id=response.headers.get("x-request-id"),
            created_at=response_data.get("created")
        )
    
    def generate_json(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Generate JSON response from Groq API.
        
        Args:
            messages: List of message dicts
            model: Model override
            temperature: Temperature override
            max_tokens: Max tokens override
            timeout: Request timeout override
            
        Returns:
            Parsed JSON dictionary
            
        Raises:
            GroqAPIError: On API errors or JSON parsing failure
        """
        response = self.chat_completion(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            response_format={"type": "json_object"}
        )
        
        try:
            return json.loads(response.content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {response.content[:200]}...")
            raise GroqAPIError(
                f"Invalid JSON in response: {str(e)}",
                response_body={"raw_content": response.content[:500]}
            )
    
    def health_check(self) -> GroqHealthStatus:
        """
        Check Groq API health status.
        
        Returns:
            GroqHealthStatus with latency and availability info
        """
        start_time = time.time()
        
        try:
            # Use models endpoint as lightweight health check
            response = self._make_request("GET", "models", timeout=5.0)
            elapsed_ms = (time.time() - start_time) * 1000
            
            data = response.json()
            
            return GroqHealthStatus(
                status="healthy",
                latency_ms=elapsed_ms,
                api_version=data.get("object"),
                timestamp=time.time()
            )
            
        except GroqTimeoutError:
            return GroqHealthStatus(
                status="degraded",
                latency_ms=(time.time() - start_time) * 1000,
                error_message="Health check timed out",
                timestamp=time.time()
            )
        
        except GroqAPIError as e:
            return GroqHealthStatus(
                status="unavailable",
                latency_ms=(time.time() - start_time) * 1000,
                error_message=str(e),
                timestamp=time.time()
            )
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get accumulated usage statistics."""
        return {
            "total_tokens_used": self._total_tokens_used,
            "total_requests": self._total_requests,
            "total_errors": self._total_errors,
            "success_rate": (
                (self._total_requests - self._total_errors) / self._total_requests * 100
                if self._total_requests > 0 else 0.0
            )
        }
    
    def close(self):
        """Close session and release resources."""
        if self._session:
            self._session.close()
            self._session = None
            logger.info("Groq client session closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False


# ============================================================================
# SERVICE FACTORY
# ============================================================================

_groq_client_instance: Optional[GroqClient] = None


def get_groq_client() -> GroqClient:
    """
    Get or create Groq client singleton.
    
    Returns:
        GroqClient instance
        
    Raises:
        GroqAuthenticationError: If API key not configured
    """
    global _groq_client_instance
    
    if _groq_client_instance is None:
        try:
            api_key = current_app.config.get("GROQ_API_KEY")
            default_model = current_app.config.get("GROQ_DEFAULT_MODEL", "llama-3.1-70b-versatile")
            max_tokens = current_app.config.get("GROQ_MAX_TOKENS", 4096)
            temperature = current_app.config.get("GROQ_TEMPERATURE", 0.7)
            request_timeout = current_app.config.get("GROQ_REQUEST_TIMEOUT", 30.0)
        except RuntimeError:
            # Outside Flask context - use defaults, key must be provided later
            api_key = None
            default_model = "llama-3.1-70b-versatile"
            max_tokens = 4096
            temperature = 0.7
            request_timeout = 30.0
        
        _groq_client_instance = GroqClient(
            api_key=api_key,
            default_model=default_model,
            max_tokens=max_tokens,
            temperature=temperature,
            request_timeout=request_timeout
        )
        
        logger.info("Groq client singleton initialized")
    
    return _groq_client_instance


def reset_groq_client():
    """Reset singleton instance (useful for testing)."""
    global _groq_client_instance
    if _groq_client_instance:
        _groq_client_instance.close()
    _groq_client_instance = None
    logger.info("Groq client singleton reset")