"""自己验证 Cognito access token，不依赖“请求一定来自 Gateway”。

否则同账号里任何能直接调用拦截器的身份，都可以编一个令牌取出别人的凭证。
"""
import jwt


class InvalidToken(Exception):
    """令牌不可信。reason 只是错误类别，可以写日志。"""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class KeysUnavailable(Exception):
    """暂时取不到 Cognito 公钥，无法判断，按拒绝处理。"""


class TokenVerifier:
    def __init__(self, issuer, client_id, keys=None):
        self.issuer, self.client_id = issuer, client_id
        # 公钥缓存在进程里，1 小时后或遇到没见过的 kid 时重取。地址由部署时写死的 issuer 决定。
        self.keys = keys or jwt.PyJWKClient(f"{issuer}/.well-known/jwks.json", lifespan=3600, timeout=3)

    def subject(self, token):
        """验证签名、签发者、有效期、客户端和用途，返回 sub。"""
        try:
            key = self.keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(token, key, algorithms=["RS256"], issuer=self.issuer,
                                options={"require": ["exp", "iss", "sub", "client_id", "token_use"], "verify_aud": False})   # Cognito 的 access token 没有 aud
        except (jwt.PyJWKClientConnectionError, OSError):
            raise KeysUnavailable from None
        except jwt.PyJWTError as e:
            raise InvalidToken(type(e).__name__) from None
        if claims["token_use"] == "access" and claims["client_id"] == self.client_id and claims["sub"]:
            return claims["sub"]
        raise InvalidToken("WrongClientOrUse")
