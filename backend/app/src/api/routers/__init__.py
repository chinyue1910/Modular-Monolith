from .authentication import router as authentication_router
from .device_setting import router as device_setting_router
from .electricity_band_comparison import router as electricity_band_comparison_router
from .electricity_usage_analysis import router as electricity_usage_analysis_router
from .gateway_setting import router as gateway_setting_router
from .group_node import router as group_node_router
from .line_bot_setting import router as line_bot_setting_router
from .line_user_manage import router as line_user_manage_router
from .plant_setting import router as plant_setting_router
from .role_setting import router as role_setting_router
from .scada_setting import router as scada_setting_router
from .sensor_tag_setting import router as sensor_tag_setting_router
from .user_manage import router as user_manage_router
from .maintenance_review import router as maintenance_review_router
from .routine_maintenance import router as routine_maintenance_router
from .approval_tracking import router as approval_tracking_router
from .incident_management import router as incident_management_router
from .maintenance_history import router as maintenance_history_router
from .alarm_setting import router as alarm_setting_router
from .alarm_statistics import router as alarm_statistics_router
from .realtime_monitor import router as realtime_monitor_router
from .history_data import router as history_data_router
from .electricity_consumption_ratio import router as electricity_consumption_ratio_router
from .electricity_consumption_statistics import router as electricity_consumption_statistics_router
from .electricity_demand_trend import router as electricity_demand_trend_router
from .ems_overview import router as ems_overview_router
from .file_manage import router as file_manage_router

__all__ = [
    "authentication_router",
    "device_setting_router",
    "electricity_band_comparison_router",
    "electricity_usage_analysis_router",
    "gateway_setting_router",
    "group_node_router",
    "line_bot_setting_router",
    "line_user_manage_router",
    "plant_setting_router",
    "role_setting_router",
    "scada_setting_router",
    "sensor_tag_setting_router",
    "user_manage_router",
    "maintenance_review_router",
    "routine_maintenance_router",
    "approval_tracking_router",
    "incident_management_router",
    "maintenance_history_router",
    "alarm_setting_router",
    "alarm_statistics_router",
    "realtime_monitor_router",
    "history_data_router",
    "electricity_consumption_ratio_router",
    "electricity_consumption_statistics_router",
    "electricity_demand_trend_router",
    "ems_overview_router",
    "file_manage_router",
]
