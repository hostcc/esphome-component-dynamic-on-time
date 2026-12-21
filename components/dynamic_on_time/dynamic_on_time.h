// SPDX-License-Identifier: Apache-2.0
// Copyright (c) 2023 Ilia Sotnikov

#pragma once
#include <vector>
#include "esphome/core/version.h"
#include "esphome/core/component.h"
#include "esphome/core/automation.h"
#include "esphome/components/time/real_time_clock.h"
#if ESPHOME_VERSION_CODE < VERSION_CODE(2026, 12, 0)
#include "esphome/components/time/automation.h"
#endif
#include "esphome/components/number/number.h"
#include "esphome/components/switch/switch.h"

namespace esphome {
namespace dynamic_on_time {

// Reconfigures a runtime schedule from Number/Switch entities.
// ESPHome <2026.12.0 owns a CronTrigger (final since 2026.7.0), so schedule
// resets reconstruct the owned instance in place (placement-new) then
// re-apply add_* configuration via the public API.
// ESPHome >=2026.12.0 is a Trigger<> and matches the live schedule from the
// clock's once-a-second on_time callback.
class DynamicOnTime : public Component, public Trigger<> {
 public:
  explicit DynamicOnTime(
      time::RealTimeClock *, number::Number *, number::Number *,
      switch_::Switch *, switch_::Switch *, switch_::Switch *,
      switch_::Switch *, switch_::Switch *, switch_::Switch *,
      switch_::Switch *, switch_::Switch *);

  void dump_config() override;
  void setup() override;

#if ESPHOME_VERSION_CODE < VERSION_CODE(2026, 12, 0)
  time::CronTrigger *get_cron_trigger() { return &this->cron_; }
  void set_automation(Automation<> *automation);
#endif

  optional<ESPTime> get_next_schedule();

 protected:
#if ESPHOME_VERSION_CODE < VERSION_CODE(2026, 12, 0)
  time::CronTrigger cron_;
  Automation<> *automation_{nullptr};
  void reset_trigger_();
#else
  bool matches_(const ESPTime &time) const;
  void on_time_(const ESPTime &time);
#endif
  time::RealTimeClock *rtc_;

  number::Number *hour_comp_;
  number::Number *minute_comp_;
  switch_::Switch *mon_comp_;
  switch_::Switch *tue_comp_;
  switch_::Switch *wed_comp_;
  switch_::Switch *thu_comp_;
  switch_::Switch *fri_comp_;
  switch_::Switch *sat_comp_;
  switch_::Switch *sun_comp_;
  switch_::Switch *disabled_comp_;
  std::vector<uint8_t> days_of_week_cache_{};

  std::vector<uint8_t> flags_to_days_of_week_(
    bool, bool, bool, bool, bool, bool, bool);

  void update_schedule_();
  optional<ESPTime> next_schedule_{};
};

}  // namespace dynamic_on_time
}  // namespace esphome
