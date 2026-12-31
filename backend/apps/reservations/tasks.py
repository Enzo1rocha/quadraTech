import logging

from celery import shared_task

from apps.reservations.services import complete_finished_reservations

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=5,
    max_retries=3,
)
def complete_reservations_task(self):
    """
    Task periódica que avança status de reservas.

    Ref: RF-RES-15, RN-09.

    Nota: com autoretry_for, o Celery já captura exceções e
    re-agenda automaticamente — não precisa de try/except com
    self.retry().
    """
    logger.info('Starting reservation completion task')
    result = complete_finished_reservations()
    logger.info('Completed reservations: %s', result)
    return result
