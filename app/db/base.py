from app.db.base_class import Base  # noqa: F401

from app.models.attendance import RdlAttendance #noqa F401
from app.models.conveyance import RdlConveyance #noqa F401 
from app.models.customer_visit import RdlCustomerVisit #noqa F401 
from app.models.customer import RplCustomerList, RplCustomerSalesOrg, RplCustomerTerritory, RplCustomerRouteHistory, RdlCustomerLocation , RdlCustomerLocationHistory # noqa: F401
from app.models.delivery_collection import RdlDeliveryCollection #noqa F401
from app.models.delivery_info_sap import RdlDeliveryInfoSap #noqa F401
from app.models.delivery_return_item import RdlDeliveryReturnItem #noqa F401
from app.models.depot import RdlDepotList  # noqa: F401
from app.models.material import RplMaterialList #noqa F401
from app.models.overdue import RdlOverdue #noqa F401
from app.models.payment import RdlPaymentHistory #noqa F401
from app.models.route import RdlRouteList, RdlRouteHistory  # noqa: F401
from app.models.sales_info_sap import RplSalesInfoSap #noqa F401
from app.models.sales_user import RplUserList #noqa F401
from app.models.user_credential import RdlUserCredential  # noqa: F401
from app.models.user import RdlUserList, RdlUserHistory  # noqa: F401
from app.models.sync_log import RdlSyncLog  # noqa: F401
from app.models.customer_sync_reject import RdlCustomerSyncReject  # noqa: F401
from app.models.transform_skip import RdlTransformSkip  # noqa: F401
from app.models.refresh_token import RdlRefreshToken  # noqa: F401
from app.models.return_reason import RdlReturnReason  # noqa: F401
from app.models.role import RdlRole  # noqa: F401
from app.models.panel_user import RdlPanelUser, RdlPanelUserDepot  # noqa: F401
from app.models.panel_credential import RdlPanelCredential  # noqa: F401
from app.models.panel_refresh_token import RdlPanelRefreshToken  # noqa: F401
from app.models.depot_day_close import RdlDepotDayClose  # noqa: F401
from app.models.depot_daily_activity import RdlDepotDailyActivity  # noqa: F401
from app.models.performance_report_daily import RdlPerformanceReportDaily  # noqa: F401
from app.models.auto_notice_rule import RdlAutoNoticeRule, RdlAutoNoticeRuleRun  # noqa: F401
from app.models.depot_notice import RdlDepotNotice, RdlDepotNoticeTarget  # noqa: F401
from app.models.email import RdlEmailContact, RdlEmailTemplate, RdlEmailTemplateAttachment  # noqa: F401
from app.models.auto_email_rule import RdlAutoEmailRule, RdlAutoEmailRuleCc, RdlAutoEmailRuleRun  # noqa: F401