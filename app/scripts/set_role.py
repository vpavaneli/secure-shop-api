"""Muda o perfil de um usuário. Uso: python -m app.scripts.set_role <email> <perfil>"""

import argparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import User
from app.security.roles import ALL_ROLES


def set_role(session: Session, email: str, role: str) -> User:
    if role not in ALL_ROLES:
        raise ValueError(f"Perfil inválido. Use um destes: {', '.join(ALL_ROLES)}")

    user = session.scalar(select(User).where(User.email == email.lower()))
    if user is None:
        raise LookupError(f"Nenhum usuário com o e-mail {email}")

    user.role = role
    session.commit()
    return user


def main() -> None:
    parser = argparse.ArgumentParser(description="Muda o perfil de um usuário.")
    parser.add_argument("email")
    parser.add_argument("role", choices=ALL_ROLES)
    args = parser.parse_args()

    with Session(engine) as session:
        try:
            user = set_role(session, args.email, args.role)
        except (ValueError, LookupError) as error:
            parser.exit(1, f"Erro: {error}\n")
        print(f"{user.email} agora tem o perfil '{user.role}'.")


if __name__ == "__main__":
    main()
