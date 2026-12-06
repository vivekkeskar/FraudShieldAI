from backend.services.login_limiter import login_guard
import os
import secrets

import httpx
import jwt

from backend.database.user_repository import revoke_user_sessions
from backend.services.auth_service import (
    JWT_SECRET,
    JWT_ALGORITHM,
    TOKEN_ISSUER,
    TOKEN_AUDIENCE
)

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse

from backend.services.auth_service import (
    authenticate_user,
    create_access_token,
    get_token_user,
    TOKEN_EXPIRY_MINUTES
)

app = FastAPI(title="FraudShield Session Gateway")

COOKIE_NAME = "fraudshield_session"

SECURE_COOKIE = (
    os.getenv("COOKIE_SECURE", "false").lower() == "true"
)

APP_URL = os.getenv(
    "PUBLIC_APP_URL",
    "http://localhost:8501"
).rstrip("/")



def render_login(error="", status_code=200):
    csrf = secrets.token_urlsafe(32)

    from html import escape

    error_html = (
        f'<div class="error" role="alert"><strong>Unable to sign in</strong>'
        f'<span>{escape(error)}</span></div>'
        if error else ""
    )

    response = HTMLResponse(f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Sign In | FraudShield AI</title>
        <style>
            * {{ box-sizing: border-box; }}
            body {{
                margin: 0;
                font-family: -apple-system, BlinkMacSystemFont,
                             "Segoe UI", sans-serif;
                color: #142840;
                background: #F8FAFC;
            }}
            .layout {{
                display: grid;
                grid-template-columns: 46% 54%;
                min-height: 100vh;
            }}
            .brand-panel {{
                background: linear-gradient(145deg,
                    #081B33, #102D50, #173F69);
                color: white;
                padding: 60px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                position: relative;
                overflow: hidden;
            }}
            .brand {{
                display: flex;
                align-items: center;
                gap: 14px;
                font-size: 22px;
                font-weight: 700;
            }}
            .logo {{
                width: 48px;
                height: 48px;
                display: grid;
                place-items: center;
                border-radius: 14px;
                background: #FFFFFF15;
                border: 1px solid #FFFFFF30;
            }}
            .hero {{
                max-width: 500px;
                margin: 65px 0;
            }}
            .eyebrow {{
                color: #93C5FD;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 2px;
                text-transform: uppercase;
            }}
            .hero h1 {{
                font-size: clamp(32px, 3.5vw, 52px);
                line-height: 1.15;
                letter-spacing: -1.5px;
                margin: 22px 0;
            }}
            .hero p {{
                color: #B9CBE0;
                font-size: 16px;
                line-height: 1.8;
            }}
            .features {{
                margin-top: 38px;
                display: grid;
                gap: 18px;
            }}
            .feature {{
                display: flex;
                align-items: center;
                gap: 12px;
                font-size: 14px;
                color: #DCE8F6;
            }}
            .check {{
                background: #FFFFFF12;
                border: 1px solid #FFFFFF20;
                border-radius: 8px;
                padding: 8px 11px;
                color: #93C5FD;
            }}
            .brand-footer {{
                color: #9DB3CC;
                font-size: 12px;
                line-height: 1.8;
            }}
            .login-panel {{
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 48px 28px;
            }}
            .login-box {{
                width: 100%;
                max-width: 420px;
            }}
            .portal {{
                color: #52677E;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1.5px;
                text-transform: uppercase;
            }}
            h2 {{
                font-size: 34px;
                letter-spacing: -1px;
                margin: 15px 0 8px;
            }}
            .subtitle {{
                color: #64748B;
                font-size: 14px;
                line-height: 1.7;
                margin-bottom: 32px;
            }}
            label {{
                display: block;
                font-size: 13px;
                font-weight: 600;
                margin-bottom: 9px;
            }}
            input:not([type="hidden"]) {{
                width: 100%;
                height: 52px;
                border: 1px solid #CBD5E1;
                border-radius: 9px;
                background: white;
                padding: 0 15px;
                font-size: 14px;
                color: #142840;
                outline: none;
                transition: border-color .2s, box-shadow .2s;
            }}
            input:focus {{
                border-color: #376A9F;
                box-shadow: 0 0 0 3px #173B6312;
            }}
            .field {{ margin-bottom: 23px; }}
            .password-wrap {{ position: relative; }}
            .password-wrap input {{ padding-right: 72px; }}
            .toggle {{
                position: absolute;
                right: 12px;
                top: 16px;
                background: transparent;
                border: none;
                color: #52677E;
                cursor: pointer;
                font-weight: 600;
                font-size: 12px;
            }}
            .submit {{
                width: 100%;
                height: 52px;
                border: none;
                border-radius: 9px;
                background: #173B63;
                color: white;
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                transition: background .2s;
            }}
            .submit:hover {{ background: #102D50; }}
            .error {{
                background: #FFF1F2;
                border: 1px solid #FECDD3;
                border-left: 3px solid #BE123C;
                border-radius: 9px;
                color: #9F1239;
                padding: 15px;
                margin-bottom: 24px;
                font-size: 13px;
                line-height: 1.6;
            }}
            .error span {{
                display: block;
                margin-top: 4px;
            }}
            .security {{
                margin-top: 28px;
                padding-top: 22px;
                border-top: 1px solid #E2E8F0;
                text-align: center;
                font-size: 12px;
                color: #64748B;
                line-height: 1.8;
            }}
            .help {{
                margin-top: 20px;
                text-align: center;
                font-size: 12px;
                color: #64748B;
            }}
            @media(max-width: 850px) {{
                .layout {{ grid-template-columns: 1fr; }}
                .brand-panel {{ padding: 28px; }}
                .hero, .brand-footer {{ display: none; }}
                .login-panel {{ padding: 50px 24px; }}
            }}
        </style>
    </head>
    <body>
        <main class="layout">
            <section class="brand-panel">
                <div class="brand">
                    <div class="logo">
                        <svg width="27" height="27"
                             viewBox="0 0 24 24" fill="none"
                             stroke="white" stroke-width="1.7"
                             aria-hidden="true">
                            <path d="M12 2L3 6V11C3 17 7 21 12 23
                                     C17 21 21 17 21 11V6L12 2Z"/>
                            <path d="M8 12L11 15L16 9"/>
                        </svg>
                    </div>
                    FraudShield AI
                </div>

                <div class="hero">
                    <div class="eyebrow">Fraud Intelligence Platform</div>
                    <h1>Investigate smarter.<br>Respond with confidence.</h1>
                    <p>
                        A unified workspace for AI-assisted fraud
                        investigation, incident reporting and risk assessment.
                    </p>

                    <div class="features">
                        <div class="feature">
                            <span class="check">01</span>
                            Intelligent voice investigations
                        </div>
                        <div class="feature">
                            <span class="check">02</span>
                            AI-powered fraud analysis
                        </div>
                        <div class="feature">
                            <span class="check">03</span>
                            Centralized case management
                        </div>
                    </div>
                </div>

                <div class="brand-footer">
                    FraudShield Voice AI<br>
                    Simulated banking fraud assistance platform.
                </div>
            </section>

            <section class="login-panel">
                <div class="login-box">
                    <div class="portal">Authorized Access Portal</div>
                    <h2>Welcome back</h2>
                    <p class="subtitle">
                        Sign in to your FraudShield workspace.
                    </p>

                    {error_html}

                    <form method="post" action="/session/login">
                        <input type="hidden" name="csrf" value="{csrf}">

                        <div class="field">
                            <label for="email">Email address</label>
                            <input id="email" type="email" name="email"
                                   placeholder="Enter your email address"
                                   autocomplete="username"
                                   maxlength="255" required>
                        </div>

                        <div class="field">
                            <label for="password">Password</label>
                            <div class="password-wrap">
                                <input id="password" type="password"
                                       name="password"
                                       placeholder="Enter your password"
                                       autocomplete="current-password"
                                       maxlength="128" required>
                                <button type="button" class="toggle"
                                        id="toggle" aria-controls="password"
                                        aria-pressed="false">Show</button>
                            </div>
                        </div>

                        <button class="submit" type="submit">
                            Sign in to workspace
                        </button>
                    </form>

                    <div class="help">
                        Need help accessing your account?
                        Contact your administrator.
                    </div>

                    <div class="security">
                        Restricted access &middot; Session-based authentication<br>
                        For authorized personnel only.
                    </div>
                </div>
            </section>
        </main>

        <script>
            const password = document.getElementById("password");
            const toggle = document.getElementById("toggle");

            toggle.addEventListener("click", function() {{
                const visible = password.type === "password";
                password.type = visible ? "text" : "password";
                toggle.textContent = visible ? "Hide" : "Show";
                toggle.setAttribute("aria-pressed", String(visible));
            }});
        </script>
    </body>
    </html>
    """, status_code=status_code)

    response.set_cookie(
        "fraudshield_csrf",
        csrf,
        httponly=True,
        secure=SECURE_COOKIE,
        samesite="strict",
        max_age=600
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response


@app.get("/session/login")
def login_form():
    return render_login()


@app.post("/session/login")
async def login(request: Request):
    form = await request.form()

    csrf = str(form.get("csrf", ""))
    expected = request.cookies.get("fraudshield_csrf", "")

    if not expected or not secrets.compare_digest(csrf, expected):
        return render_login(
            "Your login request has expired. Please try again.",
            status_code=403
        )

    email = str(form.get("email", ""))
    password = str(form.get("password", ""))

    if not 3 <= len(email) <= 255 or not 1 <= len(password) <= 128:
        return render_login(
            "Invalid email or password. Please try again.",
            status_code=401
        )

    from starlette.concurrency import run_in_threadpool

    def guarded_authenticate():
        with login_guard(email):
            return authenticate_user(email, password)

    try:
        user = await run_in_threadpool(guarded_authenticate)

    except HTTPException as error:
        if error.status_code != 429:
            raise

        response = render_login(
            "Too many login attempts. Please try again later.",
            status_code=429
        )

        response.headers.update(error.headers or {})
        return response

    if user is None:
        return render_login(
            "Invalid email or password. Please check your credentials.",
            status_code=401
        )

    response = RedirectResponse(APP_URL, status_code=303)

    response.set_cookie(
        COOKIE_NAME,
        create_access_token(user),
        httponly=True,
        secure=SECURE_COOKIE,
        samesite="lax",
        max_age=TOKEN_EXPIRY_MINUTES * 60,
        path="/"
    )

    response.delete_cookie("fraudshield_csrf")
    response.headers["Cache-Control"] = "no-store"

    return response



@app.get("/session/signout")
def signout_form():
    csrf = secrets.token_urlsafe(32)

    response = HTMLResponse(f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>FraudShield - Sign Out</title>
        <style>
            body {{
                background: #F1F5F9;
                font-family: Arial, sans-serif;
                display: grid;
                place-items: center;
                min-height: 100vh;
                margin: 0;
            }}
            .card {{
                background: white;
                padding: 36px;
                border-radius: 16px;
                width: 320px;
                text-align: center;
            }}
            button {{
                background: #173B63;
                color: white;
                padding: 14px;
                width: 100%;
                border: none;
                border-radius: 8px;
                cursor: pointer;
            }}
        </style>
    </head>
    <body>
        <div class="card">
            <h2>Secure Sign Out</h2>
            <p>Sign out of all active sessions?</p>
            <form method="post" action="/session/logout">
                <input type="hidden" name="csrf" value="{csrf}">
                <button type="submit">Confirm Sign Out</button>
            </form>
        </div>
    </body>
    </html>
    """)

    response.set_cookie(
        "fraudshield_logout_csrf",
        csrf,
        httponly=True,
        secure=SECURE_COOKIE,
        samesite="strict",
        max_age=300
    )

    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/session/logout")
async def logout(request: Request):
    form = await request.form()

    csrf = str(form.get("csrf", ""))
    expected = request.cookies.get(
        "fraudshield_logout_csrf", ""
    )

    if not expected or not secrets.compare_digest(csrf, expected):
        raise HTTPException(403, "Invalid logout request.")

    token = request.cookies.get(COOKIE_NAME)

    if token:
        try:
            payload = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=[JWT_ALGORITHM],
                issuer=TOKEN_ISSUER,
                audience=TOKEN_AUDIENCE,
                options={
                    "require": [
                        "sub", "iat", "exp",
                        "iss", "aud", "token_version"
                    ]
                }
            )

            if type(payload["token_version"]) is not int:
                raise ValueError("Invalid token version.")

            from starlette.concurrency import run_in_threadpool

            await run_in_threadpool(
                revoke_user_sessions,
                int(payload["sub"]),
                payload["token_version"]
            )

        except (jwt.InvalidTokenError, ValueError, TypeError):
            pass

        except Exception:
            raise HTTPException(
                503,
                "Sign out could not be completed. Please retry."
            )

    response = RedirectResponse(
        "/session/login",
        status_code=303
    )

    response.delete_cookie(
        COOKIE_NAME,
        path="/",
        httponly=True,
        secure=SECURE_COOKIE,
        samesite="lax"
    )

    response.delete_cookie("fraudshield_logout_csrf")
    response.headers["Cache-Control"] = "no-store"

    return response
