from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta

from src.modules.work_order.application import work_order_module

from ...domain.entities import MaintainRuleException, WorkOrder
from ...domain.events import MaintainRuleApprovedEvent
from ...domain.repositories import MaintainRuleRepository, WorkOrderRepository
from ...domain.value_objects import IntervalDaysRule, TimesEndRule, UntilEndRule
from ..services import InstantCacheService


@work_order_module.add_domain_event_handler(MaintainRuleApprovedEvent)
async def maintain_rule_approved(
    event: MaintainRuleApprovedEvent,
    instant_cache_service: InstantCacheService,
    maintain_rule_repository: MaintainRuleRepository,
    work_order_repository: WorkOrderRepository,
) -> None:
    maintain_rule = await maintain_rule_repository.get_by_id(event.aggregate_id)
    if maintain_rule is None:
        return

    if maintain_rule.recurrence_rule is None:
        work_order = WorkOrder.create(
            maintain_rule_id=maintain_rule.id,
            work_order_type=maintain_rule.work_order_type,
            device_id=maintain_rule.device.id,
            info=maintain_rule.info.info,
            dispatch_at=datetime.combine(maintain_rule.start_at.date(), maintain_rule.dispatch_at)
            if maintain_rule.start_at.time() <= maintain_rule.dispatch_at
            else datetime.combine(
                maintain_rule.start_at.date() + timedelta(days=1), maintain_rule.dispatch_at
            ),
            remark=maintain_rule.info.remark,
        )
        return await work_order_repository.add(work_order)

    if isinstance(maintain_rule.recurrence_rule, IntervalDaysRule):
        exceptions_mapped: dict[datetime, MaintainRuleException] = {
            exception.recurrence_at: exception
            for exception in maintain_rule.maintain_rule_exceptions
        }

        if maintain_rule.end_rule is None:
            begin_at = maintain_rule.start_at
            while begin_at <= begin_at + relativedelta(year=1):
                if begin_at in exceptions_mapped:
                    await instant_cache_service.add(
                        maintain_rule_id=maintain_rule.id,
                        recurrence_at=begin_at,
                        info=exceptions_mapped[begin_at].info.info,
                        device_id=exceptions_mapped[begin_at].device.id,
                        dispatch_at=exceptions_mapped[begin_at].dispatch_at,
                        remark=exceptions_mapped[begin_at].info.remark,
                    )
                else:
                    await instant_cache_service.add(
                        maintain_rule_id=maintain_rule.id,
                        recurrence_at=begin_at,
                        info=maintain_rule.info.info,
                        device_id=maintain_rule.device.id,
                        dispatch_at=datetime.combine(begin_at.date(), maintain_rule.dispatch_at)
                        if begin_at.time() <= maintain_rule.dispatch_at
                        else datetime.combine(
                            begin_at.date() + timedelta(days=1),
                            maintain_rule.dispatch_at,
                        ),
                        remark=maintain_rule.info.remark,
                    )
                begin_at += maintain_rule.recurrence_rule.delta
            return

        if isinstance(maintain_rule.end_rule, UntilEndRule):
            begin_at = maintain_rule.start_at
            while begin_at <= maintain_rule.end_rule.end_at:
                if begin_at in exceptions_mapped:
                    await instant_cache_service.add(
                        maintain_rule_id=maintain_rule.id,
                        recurrence_at=begin_at,
                        info=exceptions_mapped[begin_at].info.info,
                        device_id=exceptions_mapped[begin_at].device.id,
                        dispatch_at=exceptions_mapped[begin_at].dispatch_at,
                        remark=exceptions_mapped[begin_at].info.remark,
                    )
                else:
                    await instant_cache_service.add(
                        maintain_rule_id=maintain_rule.id,
                        recurrence_at=begin_at,
                        info=maintain_rule.info.info,
                        device_id=maintain_rule.device.id,
                        dispatch_at=datetime.combine(begin_at.date(), maintain_rule.dispatch_at)
                        if begin_at.time() <= maintain_rule.dispatch_at
                        else datetime.combine(
                            begin_at.date() + timedelta(days=1),
                            maintain_rule.dispatch_at,
                        ),
                        remark=maintain_rule.info.remark,
                    )
                begin_at += maintain_rule.recurrence_rule.delta
            return

        if isinstance(maintain_rule.end_rule, TimesEndRule):
            begin_at = maintain_rule.start_at
            for _ in range(maintain_rule.end_rule.times):
                if begin_at in exceptions_mapped:
                    await instant_cache_service.add(
                        maintain_rule_id=maintain_rule.id,
                        recurrence_at=begin_at,
                        info=exceptions_mapped[begin_at].info.info,
                        device_id=exceptions_mapped[begin_at].device.id,
                        dispatch_at=exceptions_mapped[begin_at].dispatch_at,
                        remark=exceptions_mapped[begin_at].info.remark,
                    )
                else:
                    await instant_cache_service.add(
                        maintain_rule_id=maintain_rule.id,
                        recurrence_at=begin_at,
                        info=maintain_rule.info.info,
                        device_id=maintain_rule.device.id,
                        dispatch_at=datetime.combine(begin_at.date(), maintain_rule.dispatch_at)
                        if begin_at.time() <= maintain_rule.dispatch_at
                        else datetime.combine(
                            begin_at.date() + timedelta(days=1),
                            maintain_rule.dispatch_at,
                        ),
                        remark=maintain_rule.info.remark,
                    )
                begin_at += maintain_rule.recurrence_rule.delta
            return
