from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, contains_eager

from app.core.exceptions import ConflitAvis
from app.models.avis import UN_SEUL_AVIS, Avis
from app.models.reservation import Reservation


class AvisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def existe_pour(self, reservation_id: int) -> bool:
        return bool(self.db.scalar(select(exists().where(Avis.reservation_id == reservation_id))))

    def list_par_item(self, item_id: int, *, skip: int = 0, limit: int = 20) -> list[Avis]:
        stmt = (
            select(Avis)
            .join(Avis.reservation)
            .options(contains_eager(Avis.reservation).joinedload(Reservation.borrower))
            .where(Reservation.item_id == item_id)
            .order_by(Avis.created_at.desc(), Avis.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def add(self, avis: Avis) -> Avis:
        try:
            with self.db.begin_nested():   # en cas d'échec, la session reste utilisable
                self.db.add(avis)
                self.db.flush()
        except IntegrityError as exc:
            if getattr(exc.orig, "diag", None) and exc.orig.diag.constraint_name == UN_SEUL_AVIS:
                raise ConflitAvis("Vous avez déjà donné votre avis sur ce prêt") from exc
            raise
        self.db.refresh(avis)
        return avis
