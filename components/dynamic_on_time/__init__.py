'''
Defines the ESPHome integration schema and code generation logic for the
component.
'''
from esphome.const import (
    CONF_ID,
    CONF_ON_TIME,
    CONF_HOUR,
    CONF_MINUTE,
    __version__ as ESPHOME_VERSION,
)
import esphome.config_validation as cv
import esphome.codegen as cg
from esphome import automation
from esphome.components.number import Number
from esphome.components.switch import Switch
from esphome.components.time import RealTimeClock

MULTI_CONF = True
DEPENDENCIES = ["time", "number", "switch"]
CODEOWNERS = ["@hostcc"]

CONF_RTC = 'rtc'
CONF_MON = 'mon'
CONF_TUE = 'tue'
CONF_WED = 'wed'
CONF_THU = 'thu'
CONF_FRI = 'fri'
CONF_SAT = 'sat'
CONF_SUN = 'sun'
CONF_DISABLED = 'disabled'

# ESPHome 2026.12.0 removed time::CronTrigger. From that version the clock
# delivers once-a-second callbacks sized by TIME_ON_TIME_COUNT.
_CLOCK_CALLBACKS = cv.Version.parse(ESPHOME_VERSION) >= cv.Version(2026, 12, 0)
if _CLOCK_CALLBACKS:
    # Shares CORE state with the time component's TIME_ON_TIME_COUNT counter.
    _request_on_time_slot = cg.slot_counter("TIME_ON_TIME_COUNT")

dynamic_on_time_ns = cg.esphome_ns.namespace("dynamic_on_time")
# pylint: disable=invalid-name
DynamicOnTimeComponent = dynamic_on_time_ns.class_(
    "DynamicOnTime", cg.Component
)

CONFIG_SCHEMA = cv.Schema({
    cv.GenerateID(): cv.declare_id(DynamicOnTimeComponent),
    cv.Required(CONF_RTC): cv.use_id(RealTimeClock),
    cv.Required(CONF_HOUR): cv.use_id(Number),
    cv.Required(CONF_MINUTE): cv.use_id(Number),
    cv.Required(CONF_MON): cv.use_id(Switch),
    cv.Required(CONF_TUE): cv.use_id(Switch),
    cv.Required(CONF_WED): cv.use_id(Switch),
    cv.Required(CONF_THU): cv.use_id(Switch),
    cv.Required(CONF_FRI): cv.use_id(Switch),
    cv.Required(CONF_SAT): cv.use_id(Switch),
    cv.Required(CONF_SUN): cv.use_id(Switch),
    cv.Required(CONF_DISABLED): cv.use_id(Switch),
    cv.Required(CONF_ON_TIME): automation.validate_automation({}),
}).extend(cv.COMPONENT_SCHEMA)


async def to_code(config):
    '''
    Generates code from YAML definition.
    '''
    # ESPHome 2026.9.0 (esphome#18750) compiles time triggers only when
    # USE_TIME_TRIGGERS is set. Stock time codegen emits that define only
    # for YAML time.on_time / time.on_time_sync, so host and ESP32 builds
    # fail without it. This component owns the dynamic on_time path, so it
    # must emit the define itself.
    cg.add_define("USE_TIME_TRIGGERS")

    rtc = await cg.get_variable(config[CONF_RTC])
    var = cg.new_Pvariable(
        config[CONF_ID],
        rtc,
        await cg.get_variable(config[CONF_HOUR]),
        await cg.get_variable(config[CONF_MINUTE]),
        await cg.get_variable(config[CONF_MON]),
        await cg.get_variable(config[CONF_TUE]),
        await cg.get_variable(config[CONF_WED]),
        await cg.get_variable(config[CONF_THU]),
        await cg.get_variable(config[CONF_FRI]),
        await cg.get_variable(config[CONF_SAT]),
        await cg.get_variable(config[CONF_SUN]),
        await cg.get_variable(config[CONF_DISABLED]),
    )
    await cg.register_component(var, config)

    if _CLOCK_CALLBACKS:
        # One callback slot per instance on this clock. The key matches the
        # time component so YAML on_time entries and dynamic_on_time share
        # the per-clock TIME_ON_TIME_COUNT.
        _request_on_time_slot(str(rtc))
        cg.add(rtc.start_on_time_checks())
        trigger = var
        for conf in config[CONF_ON_TIME]:
            await automation.build_automation(trigger, [], conf)
        return

    # Attach on_time automations to the owned CronTrigger and save the
    # Automation* so schedule resets can restore set_automation_parent().
    trigger = var.get_cron_trigger()
    for conf in config[CONF_ON_TIME]:
        autom = await automation.build_automation(trigger, [], conf)
        cg.add(var.set_automation(autom))
