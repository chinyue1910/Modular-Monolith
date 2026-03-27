from .value_objects import (
    Module,
    ModuleItem,
    Permission,
    DeviceAttributeMetaData,
    DeviceCategory,
    DeviceTypeEnum,
)


class DeviceTypeRegistry:
    _device_types: dict[str, DeviceCategory] = {
        DeviceTypeEnum.power_meter: DeviceCategory(
            en_name=DeviceTypeEnum.power_meter,
            zh_name="電表",
            required_attributes={
                "voltage": DeviceAttributeMetaData(en_name="voltage", zh_name="電壓", unit="V"),
                "current": DeviceAttributeMetaData(en_name="current", zh_name="電流", unit="A"),
                "power": DeviceAttributeMetaData(en_name="power", zh_name="功率", unit="kW"),
                "frequency": DeviceAttributeMetaData(
                    en_name="frequency", zh_name="頻率", unit="Hz"
                ),
                "energy_cumulative": DeviceAttributeMetaData(
                    en_name="energy_cumulative", zh_name="累積用電量", unit="kWh"
                ),
            },
        ),
        DeviceTypeEnum.temperature_sensor: DeviceCategory(
            en_name=DeviceTypeEnum.temperature_sensor,
            zh_name="溫度感測器",
            required_attributes={
                "temperature": DeviceAttributeMetaData(
                    en_name="temperature", zh_name="溫度", unit="°C"
                ),
            },
        ),
        DeviceTypeEnum.other: DeviceCategory(
            en_name=DeviceTypeEnum.other,
            zh_name="其他",
            required_attributes={},
        ),
    }

    @classmethod
    def get_by_type(cls, device_type: DeviceTypeEnum) -> DeviceCategory:
        device_category = cls._device_types.get(device_type, None)
        return device_category if device_category else cls._device_types["other"]

    @classmethod
    def get_all_device_type_names(cls) -> list[str]:
        return list(cls._device_types.keys())

    @classmethod
    def get_all_device_types(cls) -> list[DeviceCategory]:
        return list(cls._device_types.values())


class PermissionRegistry:
    _modules: dict[str, Module] = {
        "overview": Module(en_name="overview", zh_name="總覽"),
        "scada": Module(en_name="scada", zh_name="SCADA"),
        "device": Module(en_name="device", zh_name="設備管理"),
        "alert": Module(en_name="alert", zh_name="告警統計"),
        "chiller": Module(en_name="chiller", zh_name="冰機管理"),
        "air_compressor": Module(en_name="air_compressor", zh_name="空壓機管理"),
        "energy_saving": Module(en_name="energy_saving", zh_name="節能管理"),
        "pgm": Module(en_name="pgm", zh_name="發電管理"),
        "ems": Module(en_name="ems", zh_name="電能管理"),
        "work_order": Module(en_name="work_order", zh_name="維運管理"),
        "eam": Module(en_name="eam", zh_name="資產管理"),
        "file_manage": Module(en_name="file_manage", zh_name="檔案管理"),
        "income": Module(en_name="income", zh_name="收益管理"),
        "plant_manage": Module(en_name="plant_manage", zh_name="案場管理"),
        "system_setting": Module(en_name="system_setting", zh_name="系統設定"),
        "platform_setting": Module(en_name="platform_setting", zh_name="平台設定"),
        "time_of_use": Module(en_name="time_of_use", zh_name="時段電價管理"),
    }

    _module_items: dict[str, ModuleItem] = {
        "custom_overview": ModuleItem(
            en_name="custom_overview",
            zh_name="客製化總覽",
            module=_modules["overview"],
        ),
        "scada": ModuleItem(
            en_name="scada",
            zh_name="SCADA",
            module=_modules["scada"],
        ),
        "group_node": ModuleItem(
            en_name="group_node",
            zh_name="群組設定",
            module=_modules["device"],
        ),
        "realtime_monitor": ModuleItem(
            en_name="realtime_monitor",
            zh_name="即時監控",
            module=_modules["device"],
        ),
        "history_data": ModuleItem(
            en_name="history_data",
            zh_name="歷史數據",
            module=_modules["device"],
        ),
        "chiller_overview": ModuleItem(
            en_name="chiller_overview",
            zh_name="冰機總覽",
            module=_modules["chiller"],
        ),
        "air_compressor_overview": ModuleItem(
            en_name="air_compressor_overview",
            zh_name="空壓機總覽",
            module=_modules["air_compressor"],
        ),
        "energy_saving_overview": ModuleItem(
            en_name="energy_saving_overview",
            zh_name="節能總覽",
            module=_modules["energy_saving"],
        ),
        "realtime_data": ModuleItem(
            en_name="realtime_data",
            zh_name="即時電力查詢",
            module=_modules["energy_saving"],
        ),
        "cross_factor_analysis": ModuleItem(
            en_name="cross_factor_analysis",
            zh_name="參數交叉分析",
            module=_modules["energy_saving"],
        ),
        "power_ratio": ModuleItem(
            en_name="power_ratio",
            zh_name="節用電比例分布",
            module=_modules["energy_saving"],
        ),
        "power_statistics": ModuleItem(
            en_name="power_statistics",
            zh_name="節能數據統計",
            module=_modules["energy_saving"],
        ),
        "daily_saving_list": ModuleItem(
            en_name="daily_saving_list",
            zh_name="每日設備節能清單",
            module=_modules["energy_saving"],
        ),
        "power_overview": ModuleItem(
            en_name="power_overview",
            zh_name="發電總覽",
            module=_modules["pgm"],
        ),
        "instance_power_generation": ModuleItem(
            en_name="instance_power_generation",
            zh_name="實時發電數據",
            module=_modules["pgm"],
        ),
        "power_generation_statistics": ModuleItem(
            en_name="power_generation_statistics",
            zh_name="發電數據統計",
            module=_modules["pgm"],
        ),
        "power_generation_efficiency_analysis": ModuleItem(
            en_name="power_generation_efficiency_analysis",
            zh_name="發電量分析",
            module=_modules["pgm"],
        ),
        "power_generation_analysis": ModuleItem(
            en_name="power_generation_analysis",
            zh_name="發電效率分析",
            module=_modules["pgm"],
        ),
        "operating_instructions": ModuleItem(
            en_name="operating_instructions",
            zh_name="操作導引",
            module=_modules["pgm"],
        ),
        "ems_overview": ModuleItem(
            en_name="ems_overview",
            zh_name="電能總覽",
            module=_modules["ems"],
        ),
        "electricity_consumption_ratio": ModuleItem(
            en_name="electricity_consumption_ratio",
            zh_name="用電佔比",
            module=_modules["ems"],
        ),
        "electricity_consumption_statistics": ModuleItem(
            en_name="electricity_consumption_statistics",
            zh_name="用電統計",
            module=_modules["ems"],
        ),
        "electricity_demand_trend": ModuleItem(
            en_name="electricity_demand_trend",
            zh_name="用電需量趨勢",
            module=_modules["ems"],
        ),
        "maintenance_overview": ModuleItem(
            en_name="maintenance_overview",
            zh_name="維運總覽",
            module=_modules["work_order"],
        ),
        "routine_maintenance": ModuleItem(
            en_name="routine_maintenance",
            zh_name="例行保養",
            module=_modules["work_order"],
        ),
        "approval_tracking": ModuleItem(
            en_name="approval_tracking",
            zh_name="審核進度",
            module=_modules["work_order"],
        ),
        "maintenance_review": ModuleItem(
            en_name="maintenance_review",
            zh_name="工單審核",
            module=_modules["work_order"],
        ),
        "incident_management": ModuleItem(
            en_name="incident_management",
            zh_name="事故管理",
            module=_modules["work_order"],
        ),
        "maintenance_history": ModuleItem(
            en_name="maintenance_history",
            zh_name="維護紀錄",
            module=_modules["work_order"],
        ),
        "alarm_setting": ModuleItem(
            en_name="alarm_setting",
            zh_name="告警設定",
            module=_modules["alert"],
        ),
        "alarm_statistics": ModuleItem(
            en_name="alarm_statistics",
            zh_name="告警統計",
            module=_modules["alert"],
        ),
        "asset_list": ModuleItem(
            en_name="asset_list",
            zh_name="資產清單",
            module=_modules["eam"],
        ),
        "asset_inventory": ModuleItem(
            en_name="asset_inventory",
            zh_name="資產盤點",
            module=_modules["eam"],
        ),
        "asset_map": ModuleItem(
            en_name="asset_map",
            zh_name="場外資產位置圖",
            module=_modules["eam"],
        ),
        "asset_custody": ModuleItem(
            en_name="asset_custody",
            zh_name="我的保管資產",
            module=_modules["eam"],
        ),
        "file_manage": ModuleItem(
            en_name="file_manage",
            zh_name="檔案管理",
            module=_modules["file_manage"],
        ),
        "income_overview": ModuleItem(
            en_name="income_overview",
            zh_name="收益總覽",
            module=_modules["income"],
        ),
        "income_statistics": ModuleItem(
            en_name="income_statistics",
            zh_name="收益統計",
            module=_modules["income"],
        ),
        "income_record": ModuleItem(
            en_name="income_record",
            zh_name="收益紀錄",
            module=_modules["income"],
        ),
        "power_comparision": ModuleItem(
            en_name="power_comparision",
            zh_name="發電量對比",
            module=_modules["income"],
        ),
        "income_actual_overview": ModuleItem(
            en_name="income_actual_overview",
            zh_name="實際收益總覽",
            module=_modules["income"],
        ),
        "device_expenses": ModuleItem(
            en_name="device_expenses",
            zh_name="發電設備支出",
            module=_modules["income"],
        ),
        "electric_bill": ModuleItem(
            en_name="electric_bill",
            zh_name="帳單管理",
            module=_modules["income"],
        ),
        "scada_setting": ModuleItem(
            en_name="scada_setting",
            zh_name="Scada 設定",
            module=_modules["plant_manage"],
        ),
        "ems_setting": ModuleItem(
            en_name="ems_setting",
            zh_name="電能可視化設定",
            module=_modules["plant_manage"],
        ),
        "plant_setting": ModuleItem(
            en_name="plant_setting",
            zh_name="案場設定",
            module=_modules["system_setting"],
        ),
        "gateway_setting": ModuleItem(
            en_name="gateway_setting",
            zh_name="收集器設定",
            module=_modules["system_setting"],
        ),
        "device_setting": ModuleItem(
            en_name="device_setting",
            zh_name="設備設定",
            module=_modules["system_setting"],
        ),
        "sensor_tag_setting": ModuleItem(
            en_name="sensor_tag_setting",
            zh_name="點位設定",
            module=_modules["system_setting"],
        ),
        "role_setting": ModuleItem(
            en_name="role_setting",
            zh_name="角色管理",
            module=_modules["platform_setting"],
        ),
        "user_manage": ModuleItem(
            en_name="user_manage",
            zh_name="帳號管理",
            module=_modules["platform_setting"],
        ),
        "line_bot_setting": ModuleItem(
            en_name="line_bot_setting",
            zh_name="LINE Bot 設定",
            module=_modules["platform_setting"],
        ),
        "line_user_manage": ModuleItem(
            en_name="line_user_manage",
            zh_name="前台使用者管理",
            module=_modules["platform_setting"],
        ),
        "electricity_usage_analysis": ModuleItem(
            en_name="electricity_usage_analysis",
            zh_name="用電查詢",
            module=_modules["time_of_use"],
        ),
        "electricity_band_comparison": ModuleItem(
            en_name="electricity_band_comparison",
            zh_name="用電比較",
            module=_modules["time_of_use"],
        ),
    }

    _permissions: dict[str, Permission] = {
        "custom_overview:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["custom_overview"],
        ),
        "group_node:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["group_node"],
        ),
        "group_node:create_node": Permission(
            en_name="create_node",
            zh_name="建立群組",
            module_item=_module_items["group_node"],
        ),
        "group_node:update_node": Permission(
            en_name="update_node",
            zh_name="修改群組",
            module_item=_module_items["group_node"],
        ),
        "group_node:delete_node": Permission(
            en_name="delete_node",
            zh_name="刪除群組",
            module_item=_module_items["group_node"],
        ),
        "realtime_monitor:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["realtime_monitor"],
        ),
        "history_data:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["history_data"],
        ),
        "history_data:export_raw_data": Permission(
            en_name="export_raw_data",
            zh_name="匯出原始資料",
            module_item=_module_items["history_data"],
        ),
        "file_manage:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["file_manage"],
        ),
        "user_manage:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["user_manage"],
        ),
        "user_manage:create_user": Permission(
            en_name="create_user",
            zh_name="建立帳號",
            module_item=_module_items["user_manage"],
        ),
        "user_manage:update_user": Permission(
            en_name="update_user",
            zh_name="更新帳號",
            module_item=_module_items["user_manage"],
        ),
        "user_manage:delete_user": Permission(
            en_name="delete_user",
            zh_name="刪除帳號",
            module_item=_module_items["user_manage"],
        ),
        "user_manage:reset_password": Permission(
            en_name="reset_password",
            zh_name="重設密碼",
            module_item=_module_items["user_manage"],
        ),
        "role_setting:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["role_setting"],
        ),
        "role_setting:create_role": Permission(
            en_name="create_role",
            zh_name="建立角色",
            module_item=_module_items["role_setting"],
        ),
        "role_setting:update_role": Permission(
            en_name="update_role",
            zh_name="更新角色",
            module_item=_module_items["role_setting"],
        ),
        "role_setting:delete_role": Permission(
            en_name="delete_role",
            zh_name="刪除角色",
            module_item=_module_items["role_setting"],
        ),
        "plant_setting:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["plant_setting"],
        ),
        "plant_setting:create_plant": Permission(
            en_name="create_plant",
            zh_name="建立案場",
            module_item=_module_items["plant_setting"],
        ),
        "plant_setting:update_plant": Permission(
            en_name="update_plant",
            zh_name="修改案場",
            module_item=_module_items["plant_setting"],
        ),
        "plant_setting:delete_plant": Permission(
            en_name="delete_plant",
            zh_name="刪除案場",
            module_item=_module_items["plant_setting"],
        ),
        "gateway_setting:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["gateway_setting"],
        ),
        "gateway_setting:update_gateway": Permission(
            en_name="update_gateway",
            zh_name="修改收集器",
            module_item=_module_items["gateway_setting"],
        ),
        "gateway_setting:delete_gateway": Permission(
            en_name="delete_gateway",
            zh_name="刪除收集器",
            module_item=_module_items["gateway_setting"],
        ),
        "device_setting:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["device_setting"],
        ),
        "device_setting:create_device": Permission(
            en_name="create_device",
            zh_name="建立設備",
            module_item=_module_items["device_setting"],
        ),
        "device_setting:update_device": Permission(
            en_name="update_device",
            zh_name="修改設備",
            module_item=_module_items["device_setting"],
        ),
        "device_setting:delete_device": Permission(
            en_name="delete_device",
            zh_name="刪除設備",
            module_item=_module_items["device_setting"],
        ),
        "sensor_tag_setting:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["sensor_tag_setting"],
        ),
        "sensor_tag_setting:delete_sensor_tag": Permission(
            en_name="delete_sensor_tag",
            zh_name="刪除點位",
            module_item=_module_items["sensor_tag_setting"],
        ),
        "sensor_tag_setting:update_sensor_tag": Permission(
            en_name="update_sensor_tag",
            zh_name="更新點位",
            module_item=_module_items["sensor_tag_setting"],
        ),
        "scada_setting:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["scada_setting"],
        ),
        "scada_setting:create_scada": Permission(
            en_name="create_scada",
            zh_name="建立Scada",
            module_item=_module_items["scada_setting"],
        ),
        "scada_setting:update_scada": Permission(
            en_name="update_scada",
            zh_name="更新Scada",
            module_item=_module_items["scada_setting"],
        ),
        "scada_setting:delete_scada": Permission(
            en_name="delete_scada",
            zh_name="刪除Scada",
            module_item=_module_items["scada_setting"],
        ),
        "line_bot_setting:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["line_bot_setting"],
        ),
        "line_bot_setting:create_line_bot": Permission(
            en_name="create_line_bot",
            zh_name="建立LINE Bot",
            module_item=_module_items["line_bot_setting"],
        ),
        "line_bot_setting:update_line_bot": Permission(
            en_name="update_line_bot",
            zh_name="更新LINE Bot",
            module_item=_module_items["line_bot_setting"],
        ),
        "line_bot_setting:delete_line_bot": Permission(
            en_name="delete_line_bot",
            zh_name="刪除LINE Bot",
            module_item=_module_items["line_bot_setting"],
        ),
        "line_user_manage:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["line_user_manage"],
        ),
        "line_user_manage:update_line_account": Permission(
            en_name="update_line_account",
            zh_name="更新LINE 帳號",
            module_item=_module_items["line_user_manage"],
        ),
        "line_user_manage:delete_line_account": Permission(
            en_name="delete_line_account",
            zh_name="刪除LINE 帳號",
            module_item=_module_items["line_user_manage"],
        ),
        "electricity_usage_analysis:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["electricity_usage_analysis"],
        ),
        "electricity_band_comparison:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["electricity_band_comparison"],
        ),
        "ems_overview:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["ems_overview"],
        ),
        "electricity_consumption_ratio:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["electricity_consumption_ratio"],
        ),
        "electricity_consumption_statistics:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["electricity_consumption_statistics"],
        ),
        "electricity_demand_trend:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["electricity_demand_trend"],
        ),
        "maintenance_overview:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["maintenance_overview"],
        ),
        "routine_maintenance:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["routine_maintenance"],
        ),
        "routine_maintenance:update_work_order": Permission(
            en_name="update_work_order",
            zh_name="更新工單",
            module_item=_module_items["routine_maintenance"],
        ),
        "approval_tracking:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["approval_tracking"],
        ),
        "approval_tracking:create_maintenance_rule": Permission(
            en_name="create_maintenance_rule",
            zh_name="建立維護規則",
            module_item=_module_items["approval_tracking"],
        ),
        "approval_tracking:update_maintenance_rule": Permission(
            en_name="update_maintenance_rule",
            zh_name="更新維護規則",
            module_item=_module_items["approval_tracking"],
        ),
        "approval_tracking:delete_maintenance_rule": Permission(
            en_name="delete_maintenance_rule",
            zh_name="刪除維護規則",
            module_item=_module_items["approval_tracking"],
        ),
        "approval_tracking:update_plant_notification": Permission(
            en_name="update_plant_notification",
            zh_name="更新案場通知設定",
            module_item=_module_items["approval_tracking"],
        ),
        "maintenance_review:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["maintenance_review"],
        ),
        "maintenance_review:review_maintenance_rule": Permission(
            en_name="review_maintenance_rule",
            zh_name="審核維護規則",
            module_item=_module_items["maintenance_review"],
        ),
        "incident_management:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["incident_management"],
        ),
        "incident_management:create_work_order": Permission(
            en_name="create_work_order",
            zh_name="建立事件",
            module_item=_module_items["incident_management"],
        ),
        "incident_management:update_work_order": Permission(
            en_name="update_work_order",
            zh_name="更新事件",
            module_item=_module_items["incident_management"],
        ),
        "incident_management:delete_work_order": Permission(
            en_name="delete_work_order",
            zh_name="刪除事件",
            module_item=_module_items["incident_management"],
        ),
        "maintenance_history:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["maintenance_history"],
        ),
        "alarm_setting:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["alarm_setting"],
        ),
        "alarm_setting:create_alert_rule": Permission(
            en_name="create_alert_rule",
            zh_name="建立告警規則",
            module_item=_module_items["alarm_setting"],
        ),
        "alarm_setting:update_alert_rule": Permission(
            en_name="update_alert_rule",
            zh_name="更新告警規則",
            module_item=_module_items["alarm_setting"],
        ),
        "alarm_setting:delete_alert_rule": Permission(
            en_name="delete_alert_rule",
            zh_name="刪除告警規則",
            module_item=_module_items["alarm_setting"],
        ),
        "alarm_setting:update_plant_notification": Permission(
            en_name="update_plant_notification",
            zh_name="更新案場通知設定",
            module_item=_module_items["alarm_setting"],
        ),
        "alarm_statistics:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["alarm_statistics"],
        ),
        "asset_list:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:create_asset_type": Permission(
            en_name="create_asset_type",
            zh_name="建立資產類別",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:update_asset_type": Permission(
            en_name="update_asset_type",
            zh_name="更新資產類別",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:delete_asset_type": Permission(
            en_name="delete_asset_type",
            zh_name="刪除資產類別",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:create_asset": Permission(
            en_name="create_asset",
            zh_name="建立資產",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:update_asset": Permission(
            en_name="update_asset",
            zh_name="更新資產",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:transfer_asset": Permission(
            en_name="transfer_asset",
            zh_name="轉移資產",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:scrap_asset": Permission(
            en_name="scrap_asset",
            zh_name="報廢資產",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:sell_asset": Permission(
            en_name="sell_asset",
            zh_name="出售資產",
            module_item=_module_items["asset_list"],
        ),
        "asset_list:delete_asset": Permission(
            en_name="delete_asset",
            zh_name="刪除資產",
            module_item=_module_items["asset_list"],
        ),
        "asset_inventory:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["asset_inventory"],
        ),
        "asset_map:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["asset_map"],
        ),
        "asset_custody:view_page": Permission(
            en_name="view_page",
            zh_name="查看頁面",
            module_item=_module_items["asset_custody"],
        ),
    }

    @classmethod
    def get_by_permission(cls, name: str) -> Permission | None:
        return cls._permissions.get(name, None)

    @classmethod
    def get_all_modules(cls) -> list[Module]:
        return list(cls._modules.values())

    @classmethod
    def get_all_module_items(cls) -> list[ModuleItem]:
        return list(cls._module_items.values())

    @classmethod
    def get_module_items_by_module(cls, module: Module) -> list[ModuleItem]:
        return [
            module_item
            for module_item in cls._module_items.values()
            if module_item.module.en_name == module.en_name
        ]

    @classmethod
    def get_all_permissions(cls) -> list[Permission]:
        return list(cls._permissions.values())
