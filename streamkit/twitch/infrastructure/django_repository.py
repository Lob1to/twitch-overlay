from __future__ import annotations

from asgiref.sync import sync_to_async

from streamkit.twitch.domain.account import TwitchAccount
from streamkit.twitch.infrastructure.django_app.models import TwitchAccountRecord


def _to_domain(r: TwitchAccountRecord) -> TwitchAccount:
    return TwitchAccount(user_id=r.user_id, login=r.login, access_token=r.access_token,
                         refresh_token=r.refresh_token, expires_at=r.expires_at, scopes=tuple(r.scopes.split()))


class DjangoAccountRepository:
    @sync_to_async
    def get(self) -> TwitchAccount | None:
        r = TwitchAccountRecord.objects.order_by("-updated_at").first()
        return _to_domain(r) if r else None

    @sync_to_async
    def save(self, account: TwitchAccount) -> None:
        TwitchAccountRecord.objects.exclude(pk=account.user_id).delete()   # una sola cuenta a la vez
        TwitchAccountRecord.objects.update_or_create(
            user_id=account.user_id,
            defaults=dict(login=account.login, access_token=account.access_token,
                          refresh_token=account.refresh_token, expires_at=account.expires_at,
                          scopes=" ".join(account.scopes)),
        )

    @sync_to_async
    def delete(self) -> None:
        TwitchAccountRecord.objects.all().delete()
