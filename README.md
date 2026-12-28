[![marketplace_badge](https://img.shields.io/badge/Marketplace-Default-orange.svg)](https://github.com/hacs/integration)
![hacs_installs](https://img.shields.io/badge/dynamic/json?label=Installs%28Reported%29&query=%24.zha_toolkit.total&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json)[![zha_installs](https://img.shields.io/badge/dynamic/json?label=vs.ZHA%20Installs&query=%24.current.integrations.zha&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fdata.json)](https://analytics.home-assistant.io/integrations)
[![Version](https://img.shields.io/github/v/release/mdeweerd/zha-toolkit)](https://github.com/mdeweerd/zha-toolkit/releases/latest)
![Downloads latest](https://img.shields.io/github/downloads/mdeweerd/zha-toolkit/latest/total.svg)
![Downloads](https://img.shields.io/github/downloads/mdeweerd/zha-toolkit/total)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white)](https://github.com/pre-commit/pre-commit)
[![Open ZHA-Toolkit inside your Home Assistant Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mdeweerd&repository=zha-toolkit&category=integration)

[ZHA Toolkit](https://github.com/mdeweerd/zha-toolkit) (Zigbee Home
Assistant Toolkit) extends the
[ZHA integration](https://www.home-assistant.io/integrations/zha) in
[Home Assistant](https://www.home-assistant.io/), an open source home
automation platform. It supplies extra methods to execute Zigbee requests
that ZHA does not offer, and helps bridge between ZHA functionality and
Home Assistant.

You can
[add ZHA Toolkit to Home Assistant](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mdeweerd&repository=zha-toolkit&category=integration)
using the
[Home Assistant Marketplace](https://www.home-assistant.io/integrations/marketplace/)
(formerly HACS, the Home Assistant Community Store). ZHA Toolkit is
available in the Marketplace's default repository list.

## Purpose

The purpose of ZHA Toolkit and its Home Assistant services is to give
direct control over the low-level Zigbee commands of ZHA or Zigpy. These
commands are not otherwise available, or too limited for some use cases.

ZHA Toolkit can also:

- Serve as a framework to do local low-level coding. ZHA Toolkit applies
  code changes immediately by reloading its python modules on each call,
  including the user custom modules.

- Provide access to some higher-level commands such as ZNP backup (and
  restore).

- Make it easier to do one-time operations when (some) Zigbee knowledge is
  sufficient. This avoids the need to understand the inner workings of ZHA
  or Zigpy (methods, quirks, etc.).

- Download Firmware referenced in
  [Koenkk/zigbee-OTA](https://github.com/Koenkk/zigbee-OTA).

### Highlights

- Reads Zigbee attributes into Home Assistant states/attributes
- Daily ZNP Coordinator backup (See blueprint)
- Provides "Low level" access to most Zigbee commands
  (read/write/(un)bind/report/cmd/discover)

# Table of Contents

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=4 --minlevel=1 -->

- [Purpose](#purpose)
  - [Highlights](#highlights)
- [Table of Contents](#table-of-contents)
- [Setup](#setup)
  - [Installing zha-toolkit from the Marketplace](#installing-zha-toolkit-from-the-marketplace)
  - [Adding zha-toolkit via the Integrations dashboard](#adding-zha-toolkit-via-the-integrations-dashboard)
  - [Setting permanent logging verbosity](#setting-permanent-logging-verbosity)
  - [Setting logger verbosity dynamically](#setting-logger-verbosity-dynamically)
- [Automations](#automations)
- [Using `zha-toolkit`](#using-zha-toolkit)
- [General recommendations](#general-recommendations)
- [Zigbee crash course](#zigbee-crash-course)
  - [Zigbee, ZHA, zha-device-handlers, zigpy, ZHA-toolkit](#zigbee-zha-zha-device-handlers-zigpy-zha-toolkit)
- [Common options](#common-options)
  - [`ieee`: A reference to the device](#ieee-a-reference-to-the-device)
  - [Response data](#response-data)
  - [Events](#events)
  - [Raise an exception on failure](#raise-an-exception-on-failure)
  - [Tries](#tries)
- [Service commands](#service-commands)
  - [`attr_read`: Read an attribute value](#attr_read-read-an-attribute-value)
    - [Example: attribute read with write to CSV file](#example-attribute-read-with-write-to-csv-file)
    - [Example of CSV output](#example-of-csv-output)
    - [Example, read attribute value from cache in HA state](#example-read-attribute-value-from-cache-in-ha-state)
  - [`attr_write`: Write(/Read) an attribute value](#attr_write-writeread-an-attribute-value)
    - [`expect_reply`: Fire-and-forget writes to sleeping devices](#expect_reply-fire-and-forget-writes-to-sleeping-devices)
  - [Binding related](#binding-related)
    - [`bind_ieee`: Bind matching cluster to another device](#bind_ieee-bind-matching-cluster-to-another-device)
    - [`binds_get`: Get binding table from the device](#binds_get-get-binding-table-from-the-device)
    - [`binds_remove_all`: Remove all device to device bindings](#binds_remove_all-remove-all-device-to-device-bindings)
      - [Response and event data](#response-and-event-data)
    - [`unbind_coordinator`: Remove all bindings to the coordinator](#unbind_coordinator-remove-all-bindings-to-the-coordinator)
  - [`conf_report`: Configure reporting](#conf_report-configure-reporting)
  - [`conf_report_read`: Read configured reporting](#conf_report_read-read-configured-reporting)
  - [`scan_device`: Scan a device/Read all attribute values](#scan_device-scan-a-deviceread-all-attribute-values)
  - [`zdo_scan_now`: Do a topology scan](#zdo_scan_now-do-a-topology-scan)
  - [Join & Network presence related](#join--network-presence-related)
    - [`handle_join`: Handle join - rediscover device](#handle_join-handle-join---rediscover-device)
    - [`misc_permit`: Permit joining with pairing events](#misc_permit-permit-joining-with-pairing-events)
    - [`misc_reinitialize`: Reinitialize device](#misc_reinitialize-reinitialize-device)
    - [`misc_reinterview`: Re-interview device (ZHA "Reconfigure")](#misc_reinterview-re-interview-device-zha-reconfigure)
    - [`reconfigure`: Reconfigure device (ZHA "Reconfigure" action)](#reconfigure-reconfigure-device-zha-reconfigure-action)
    - [`leave`](#leave)
    - [`rejoin`](#rejoin)
    - [`zdo_join_with_code`](#zdo_join_with_code)
  - [`zcl_cmd`: Send a Cluster command](#zcl_cmd-send-a-cluster-command)
    - [`zcl_cmd` Example: Send `on` command to an OnOff Cluster.](#zcl_cmd-example-send-on-command-to-an-onoff-cluster)
    - [`zcl_cmd` Example: Send `off` command to an OnOff Cluster](#zcl_cmd-example-send-off-command-to-an-onoff-cluster)
    - [`zcl_cmd` Example: "Store Scene"](#zcl_cmd-example-store-scene)
    - [`zcl_cmd` Example: "Recall Scene"](#zcl_cmd-example-recall-scene)
    - [`zcl_cmd` Example: "Add Scene"](#zcl_cmd-example-add-scene)
    - [`zcl_cmd` Example: Pass keyword arguments](#zcl_cmd-example-pass-keyword-arguments)
    - [`zcl_cmd` Example: Send a command to a group](#zcl_cmd-example-send-a-command-to-a-group)
  - [Group related services](#group-related-services)
    - [`add_group`](#add_group)
    - [`get_groups`](#get_groups)
    - [`remove_group`](#remove_group)
    - [`remove_all_groups`](#remove_all_groups)
    - [`add_to_group`](#add_to_group)
    - [`remove_from_group`](#remove_from_group)
    - [`get_zll_groups`](#get_zll_groups)
  - [EZSP/Bellows](#ezspbellows)
    - [`ezsp_backup`: Backup ezsp/bellows network data](#ezsp_backup-backup-ezspbellows-network-data)
  - [ZNP related (TI Zigbee Radio)](#znp-related-ti-zigbee-radio)
    - [`znp_nvram_backup`: Backup ZNP NVRAM data](#znp_nvram_backup-backup-znp-nvram-data)
    - [`znp_nvram_restore`: Restore ZNP NVRAM data](#znp_nvram_restore-restore-znp-nvram-data)
    - [`znp_nvram_reset`: Reset ZNP NVRAM data](#znp_nvram_reset-reset-znp-nvram-data)
    - [`znp_backup`: Backup ZNP network data](#znp_backup-backup-znp-network-data)
    - [`znp_restore`: Restore ZNP network data](#znp_restore-restore-znp-network-data)
  - [Miscellaneous](#miscellaneous)
    - [`backup`: Backup the coordinator](#backup-backup-the-coordinator)
    - [`misc_settime`: Set attributes of a Time Cluster](#misc_settime-set-attributes-of-a-time-cluster)
    - [`ota_notify` - Download/Trigger Device FW update](#ota_notify---downloadtrigger-device-fw-update)
    - [`zha_devices`: Device Information to Event or CSV or Script variable](#zha_devices-device-information-to-event-or-csv-or-script-variable)
    - [`register_services`: Reregister ZHA-Toolkit services](#register_services-reregister-zha-toolkit-services)
    - [`ha_set_state` - Update HA state](#ha_set_state---update-ha-state)
    - [`misc_energy_scan`: Perform an energy scan](#misc_energy_scan-perform-an-energy-scan)
  - [User method](#user-method)
  - [Manufacturers](#manufacturers)
    - [Tuya](#tuya)
      - [`tuya_magic` - Tuya Magic spell](#tuya_magic---tuya-magic-spell)
- [Credits/Motivation](#creditsmotivation)
- [License](#license)
- [Contributing](#contributing)

<!-- mdformat-toc end -->

# Setup

## Installing zha-toolkit from the Marketplace

ZHA Toolkit uses the Home Assistant Marketplace installation mechanism
(formerly known as HACS, the Home Assistant Community Store). It is
recommended to use the Marketplace, which also facilitates the installation
of many other custom integrations.

The Marketplace comes built into Home Assistant (since 2026.11), so there
is nothing to add. See the
[Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/).
Open **Settings > Marketplace** and look for "ZHA Toolkit" to install it.

![image](https://user-images.githubusercontent.com/1504752/156879928-e81560e1-1c10-4daf-8c17-c1f0bba0828f.png)

If you are not using the Marketplace, you need to add the files in
`custom_components/zha_toolkit` yourself. See
[installNoHacsFromZip.sh](scripts/installNoHacsFromZip.sh) and
[installNoHacsWithGit.sh](scripts/installNoHacsWithGit.sh) for possible
procedures.

## Adding zha-toolkit via the Integrations dashboard

Once the files are in place (Marketplace or manual), add the integration
from the UI. No changes to `configuration.yaml` are needed:

1. Go to **Settings > Devices & Services** and open the **Integrations**
   tab.
2. Click **Add integration**, search for "ZHA Toolkit" and select it.

The ZHA Toolkit integration is active immediately. No restart of Home
Assistant is required. (For existing setups, a legacy `zha_toolkit:` block
in `configuration.yaml` is still imported automatically.)

## Setting permanent logging verbosity

You may also want to enable debug logging. ZHA Toolkit is not verbose when
you use it occasionally. As it is a service, the log is the best way to
inform you about errors.

<a id="logging" />Logging helps you check that the commands you send have
the desired effect.

Add/update the logger configuration (in the `configuration.yaml` file):

```yaml
logger:
  # The next line sets the default logging level, for all python modules.
  # It seems "recommended" to set it to avoid too much logging.
  default: warning
  logs:
    custom_components.zha_toolkit: debug
```

## Setting logger verbosity dynamically

You can also change the log level dynamically by calling the
`logger.set_level` action. The example sets the debug level for the
`zha_toolkit` integration and for `zigpy.zcl` (which helps to see
information about the actual ZCL frames sent). This method allows you to
enable debug logging only for a limited duration:

```yaml
action: logger.set_level
data:
  custom_components.zha_toolkit: debug
  zigpy.zcl: debug
```

# Automations

Available automations:

- DAILY BACKUP OF ZNP DONGLE:
  [![Open your Home Assistant instance and show the Daily Backup Blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2Fmdeweerd%2Fzha-toolkit%2Fdev%2Fblueprints%2Fbackup_znp.yaml)
- :warning: Under test DAILY BACKUP OF ZNP/EZSP(Bellows) DONGLE TYPE:
  [![Open your Home Assistant instance and show the Daily Backup Blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2Fmdeweerd%2Fzha-toolkit%2Fdev%2Fblueprints%2Fbackup.yaml)

# Using `zha-toolkit`

This integration offers a single service (`zha_toolkit.execute`) with
several commands (the `command` parameter) that give access to ZHA/Zigbee
actions that are not otherwise available.

You can use a service in automations to send the commands on a schedule or
on other triggers. For instance, you could plan a daily backup of your
TI-ZNP USB key configuration.

More commonly, you send a Zigbee command only once: to bind one device to
another, or to set a manufacturer attribute.\
You can make such calls with the developer tools.\
The developer tools are handy to test a service before adding it to an
automation.

Go to Developer Tools > Actions in your instance:
[![Open your Home Assistant instance and show your service developer tools.](https://my.home-assistant.io/badges/developer_services.svg)](https://my.home-assistant.io/redirect/developer_services/).

Choose the generic service `zha_toolkit.execute`, or the more convenient
specific service `zha_toolkit.<COMMAND>`.\
Most parameters can be set from the UI. In some cases you may want to
switch to YAML entry: you get more flexibility, and all parameters fit in
your browser view. The UI makes it easier to select the entity, and you can
switch back and forth.

There are several examples below for different commands. You can copy/paste
them to start from.

Not all available commands are documented. The undocumented ones were in
the original repository.\
Some of these undocumented commands seem to be very specific trials from
the original authors.\
Feel free to propose documentation updates.

# General recommendations

- Check this README.
- Use [`scan_device`](#scan_device-scan-a-deviceread-all-attribute-values)
  to find out more about your device.
- Use the service response to see what happens.
- Use events to see what happens (if you cannot use the service response).
- Use `home-assistant.log` to see what happened.
- Set the log level to debug
  ([see Setup](#setting-logger-verbosity-dynamically)) to get more facts.
- Check the
  [GitHub open and closed issues](https://github.com/mdeweerd/zha-toolkit/issues?q=is%3Aissue)
- Check the
  [Home Assistant Forum](https://community.home-assistant.io/search?q=zha_toolkit)
- Check the [examples directory](examples)
- Check
  [zhaquirks](https://github.com/zigpy/zha-device-handlers/tree/dev/zhaquirks)
  for hints about available attributes and the meaning of their values
- Wake up sleepy devices (generally devices on a battery) just after
  sending a command, so that they can receive it. It is also recommended to
  set the `tries` parameter to a fairly high number for these devices. In
  some cases, more than 100 tries (more than 10 minutes) are needed to
  communicate successfully with a sleepy device.

# Zigbee crash course

Note: this crash course's wording may deviate from Zigbee's wording.

Zigbee is a wireless communication protocol used for creating networks of
devices. To understand Zigbee, we can look at it from two perspectives: the
network-oriented view and the device-oriented view.

From a network perspective, there is a coordinator, which is the main
device controlling the network (often your Home Assistant instance).\
The other devices are categorized as routers and end devices.\
Routers are permanently powered devices that store and forward messages,
while end devices can be any type of device. End devices can reply to
requests and communicate autonomously if they have reporting configurations
and bindings set up. Reporting configurations determine when a device
should communicate attribute changes, and bindings specify which device or
group should receive these changes.\
Commands, such as those triggered by a button press, can also be bound to
specific devices or groups.

From a device perspective, devices are organized into endpoints.\
An endpoint represents a function or feature of the device. For example, a
device with two switches would have an endpoint for each switch function,
and a device with a temperature and humidity sensor may have an endpoint
for each sensor.\
Endpoints can also represent Zigbee-specific functionalities like Over The
Air (OTA) updates or Green Power functionality.

Each endpoint has attributes associated with it.\
Attributes let you control the configuration of the device or retrieve
values for its current state, such as on/off status or temperature
readings.\
Attributes are grouped into clusters, which are reusable sets of features.\
Clusters represent things like on/off state, color control, temperature
measurement and energy metering.

In practice, clusters are defined on endpoints. Each attribute has a unique
address. It consists of the IEEE address (a 64-bit number), the endpoint ID
(a byte), the cluster ID (a two byte word), and the attribute ID (a two
byte word).

Attributes have different types, such as boolean, unsigned and signed byte,
arrays and timestamps. In most cases, the attribute type can be determined
automatically by tools like zha-toolkit and ZHA.

The Zigbee Cluster Library (ZCL) document defines standard attributes and
their organization in clusters. Manufacturers also have the freedom to add
their own attributes that are not defined in the ZCL.

Commands and attribute read/write operations are typically initiated from
the coordinator. Zigbee devices can also send commands to other devices,
like a switch instructing a light bulb to turn on or off.

Constantly polling devices for their internal state causes excessive
network traffic. To avoid that traffic, devices can be configured to report
their state changes to other devices in the network.\
This reporting is accompanied by bindings, which specify the devices or
groups that should receive the data.

Binding can also make an endpoint on a device respond to commands sent to a
specific group.\
For example, if you add a switch's endpoint and multiple light bulbs to a
group, the switch can control all the bulbs in that group.

When a new device is added to a Zigbee network through Home Assistant's ZHA
integration, an initial configuration is sent to the device. This
configuration sets up reporting and binding settings. These settings make
sure that the device notifies the coordinator about its state changes or
any relevant data changes. Examples are energy consumption metrics, or
simply that a light switched on.

Zigbee routers play an important role in the network by relaying messages
between devices and bridging longer distances. They also temporarily store
messages for battery-powered devices that wake up periodically. Messages
are typically stored for around 6 seconds.

Battery-powered devices are considered "sleepy" devices because they
conserve energy by sleeping most of the time. This can lead to data
requests and commands being lost if the device is asleep when they are
sent. To make sure that communication succeeds, requests may need to be
actively repeated until the sleepy device wakes up and responds.

In some cases, you must give the manufacturer ID to access a
manufacturer-specific attribute. The ID is also necessary to execute a
manufacturer-specific command that uses features specific to the device
manufacturer.

## Zigbee, ZHA, zha-device-handlers, zigpy, ZHA-toolkit

[ZHA](https://github.com/home-assistant/core/tree/dev/homeassistant/components/zha)
and
[zha-device-handlers](https://github.com/zigpy/zha-device-handlers/tree/dev/zhaquirks)
and [zigpy](https://github.com/zigpy/zigpy) intend to wrap the zigbee
attribute operations and commands so that the Zigbee device features are
immediately usable in Home Assistant. Unit tests make sure that these
integrations and libraries are of good quality.

- `zigpy` is a library/gateway that bridges the gap between Python and the
  Zigbee coordinator hardware.
- ZHA interfaces zigpy with Home Assistant.
- The zha-device-handlers library is delivered at the same time as ZHA and
  adapts "quirky" device behavior to interface with Home Assistant through
  ZHA. "Quirky" device behavior means that a device supplies functionality
  that is not, or not as, anticipated in the Zigbee specifications.
- ZHA-Toolkit helps with device functionalities that ZHA does not fully
  support yet. It also helps with scripts and automations that are not part
  of the main focus of the ZHA integration. There currently are no test
  cases, so there is less quality assurance, and a function might stop
  working at some point. ZHA-Toolkit does not autonomously monitor Zigbee
  messages to generate Home Assistant events. You can use it to poll
  devices and update state values directly, or to send commands that you
  cannot send through ZHA. ZHA-Toolkit also helps with diagnostics and with
  the configuration of devices.

# Common options

## `ieee`: A reference to the device

In almost all commands you need to give a reference to the device that you
want to control.

Easiest, use an entity name:

```yaml
action: zha_toolkit.SOME_SERVICE
data:
  # entity name (one of them)
  ieee: light.tz3000_odygigth_ts0505a_12c90efe_level_light_color_on_off
```

Harder, find and use the IEEE address:

```yaml
action: zha_toolkit.SOME_SERVICE
data:
  # Valid possibilities for the ieee address
  # The full IEEE address:
  ieee: 00:12:4b:00:24:42:d1:dc
```

Even more difficult, find and use the devices' short address, which may
change over time.

```yaml
action: zha_toolkit.SOME_SERVICE
data:
  # The short network address
  ieee: 0x2F3E
```

The `ieee` address can be the IEEE address, the short network address
(0x1203 for instance), or the entity name (example:
`light.tz3000_odygigth_ts0505a_12c90efe_level_light_color_on_off`). Be
aware that the network address can change over time but it is shorter to
enter if you know it.

There is no universal "best" way of selecting the device.

- The IEEE address is the only reference that does not change over time.
- The entity name is surely the easiest to find. As a user you can change
  it, and it is also somewhat stable when you replace a device: you could
  keep the same entity name for a different device.
- The short address might be shorter to type if you already know it. Do not
  rely on it if your scripts need to continue to work over time.

Sometimes the `command_data` field provides a reference to a device (for
instance, when binding one device to another). It has the same flexibility
as the `ieee` argument.

## Response data

The zha-toolkit services return their results as
[response data](https://www.home-assistant.io/blog/2023/07/05/release-20237/#services-can-now-respond)
for Home Assistant installations that have at least version 2023.7.

This response is available in automations and scripts by adding
`response_variable: VAR_NAME` to the `zha_toolkit` service call. That will
make the data available under VAR_NAME inside the automation or script.\
An example using the response data can be found in
[script_use_zha_devices_response.yaml](examples/script_use_zha_devices_response.yaml).

The response data feature of Home Assistant also makes the response
available when calling the service interactively.\
The image below shows an interactive attribute read using the zha-toolkit
service attr_read. The response data is shown in YAML format when the call
finishes.

![Service Response Example](images/ServiceResponse.png)

## Events

Events in Home Assistant trigger the next step in automations and scripts,
and convey data.

All zha-toolkit commands support setting event names that are fired at the
end of the command execution.

You can interactively listen for events in the Developer Tools > Events
page. This is a good way to check the result of a zha-toolkit service that
you start in another tab of your browser.

You can set the event names as follows:

```yaml
action: zha_toolkit.SERVICE_NAME
data:
  # You can set the next events to use as a trigger.
  # The event data has the result of the command
  event_success: my_read_success_trigger_event
  event_fail: my_read_fail_trigger_event
  event_done: my_read_done_trigger_event
```

It is recommended to use the `event_done` event during interactive use. You
can use `Developer Tools > Events > Listen to events` to see the result of
the service call. You need to use `Listen to events` in a separate browser
tab, `START LISTENING` and leave it open to see the data of the events.

By listening for the event, you can see the list of groups that is found
when using `zha_toolkit.get_groups` for instance.\
Otherwise you need to [set the debug level](#logging) and watch the
`home-assistant.log`. That can be useful if you do a lot of service calls
in sequence and you want to look back at what happened.

You can also leave debug logging on permanently for `zha_toolkit` if you
use it rarely. The debug output is quite verbose and tends to fill up the
logs if you use it often.

## Raise an exception on failure

```yaml
action: zha_toolkit.SERVICE_CALL
data:
  fail_exception: true
```

By default, a failed Zigbee transaction does not raise an exception: the
service call completes normally but returns `success: false` with error
details in the response data (unless the parameters are wrong).

If you want the action call in Developer Tools > Actions to fail when the
Zigbee transaction result is not `SUCCESS`, add `fail_exception: true` to
the options.

## Tries

```yaml
action: zha_toolkit.SERVICE_CALL
data:
  tries: 10
```

The `tries` parameter indicates how many times a Zigbee transaction is
repeated until it succeeds. An individual Zigbee transaction may fail
because of radio interference or because the device is sleeping.

By setting `tries: 100`, you request that Zigbee requests are repeated up
to 100 times.

This is not applied everywhere, but it is applied for attribute reading,
writing and report configuration. It is handy when you want to change the
report configuration of your battery powered thermometer for instance.

You may still need to wake them up just after sending the command so that
they can receive it.

# Service commands

Services are easy to call once, or to test, through Developer Tools >
Actions. You can also use them in scripts, automations, etc.

Quite a few services can be configured from the UI. You can start in the UI
(to select the ieee or the entity, for instance), then switch to YAML mode
to add the other parameters.

Empty UI example: ![image](images/service-config-ui.png)

An example of event data is shown below. The `data>errors` field can be
useful to understand what went wrong. The `ieee_org` field takes the
original value of the "ieee" parameter, and the `ieee` field is the actual
IEEE address found.

```json
{
  "event_type": "my_write_done_trigger_event",
  "data": {
    "ieee_org": "sensor.test_smartenergy_metering",
    "ieee": "00:12:4b:00:24:42:d1:dc",
    "command": "attr_write",
    "start_time": "2022-01-17T21:51:50.416725+00:00",
    "errors": [],
    "params": {
      "cmd_id": null,
      "endpoint_id": 1,
      "cluster_id": 0,
      "attr_id": 16,
      "attr_type": 66,
      "attr_val": "BureauTest",
      "min_interval": 60,
      "max_interval": 300,
      "reportable_change": 1,
      "dir": null,
      "manf": null,
      "tries": 1,
      "expect_reply": true,
      "args": [],
      "state_id": "sensor.test",
      "state_attr": null,
      "allow_create": true,
      "event_success": "my_write_success_trigger_event",
      "event_fail": "my_write_fail_trigger_event",
      "event_done": "my_write_done_trigger_event",
      "read_before_write": true,
      "read_after_write": true,
      "write_if_equal": false
    },
    "str": "BureauTest",
    "read_before": [
      {
        "16": "Bureau"
      },
      {}
    ],
    "result_write": [
      [
        {
          "status": 0,
          "attrid": null
        }
      ]
    ],
    "result_read": [
      {
        "16": "BureauTest"
      },
      {}
    ],
    "success": true
  },
  "origin": "LOCAL",
  "time_fired": "2022-01-17T21:52:02.066310+00:00",
  "context": {
    "id": "c5d4d0d14f7801fda3b9ad471dcbd83b",
    "parent_id": null,
    "user_id": null
  }
}
```

Home Assistant now shows the event data as a YAML structure.

These services are not documented in the sections below (besides the
undocumented EZSP commands):

- `all_routes_and_neighbours`
- `bind_group`
- `get_routes_and_neighbours`
- `ieee_ping`
- `unbind_group`
- `zdo_flood_parent_annce`
- `zdo_update_nwk_id`

## `attr_read`: Read an attribute value

Read a Zigbee attribute value, optionally write to a state.

```yaml
action: zha_toolkit.attr_read
data:
  ieee: sensor.zigbee_sensor
  # The endpoint is optional - when missing tries to find endpoint matching the cluster
  # endpoint: 1
  # Cluster Id - Can be omitted if attribute is unique string.
  cluster: 0xb04
  # Attribute Id or String - Example "pi_heating_demand"
  attribute: 0x50f
  # Optional, read the value from memory cache, do not make a Zigbee read request.
  # Can be false, true, 0, 1 or 2 where '2' requests to fallback to a real read
  # if the value is not in cache.
  use_cache: true
  # Optional, state to write the read value to
  state_id: sensor.test
  # Optional, state attribute to write the value to, when missing: writes state itself
  state_attr: option
  # Optional, when true, allows creating the state (if not the state must exist)
  allow_create: true
  # The manufacturer should be set only for manufacturer attributes
  manf: 0x1212
  # Write read value to CSV file
  # Can be useful in automation/script
  # Format: <timestamp>,<cluster_name>,<attribute_name>,<value>,<attr_id>,
  #         <cluster_id>,<endpoint_id>,<ieee>,<manf>,<attr_type>
  # Optional: CSV file to write attribute to - located in /config/csv/...
  csvout: testcsv.csv
  # optional: csvlabel (default label = name from zigpy or attribute id)
  csvlabel: MyAttributeLabel
```

### Example: attribute read with write to CSV file

```yaml
action: zha_toolkit.attr_read
data:
  ieee: light.texasinstruments_ti_samplelight_d77add01_level_light_color_on_off
  event_done: zha_done
  attribute: 0
  cluster: 0
  csvout: testcsv.csv
```

### Example of CSV output

Below is the result in `/config/csv/testcsv.csv` produced by the
`attr_read` shown above.

```csv
2022-02-01T00:10:50.202707+00:00,Basic,zcl_version,1,0x0000,0x0000,11,00:12:4b:00:01:dd:7a:d7,,0x20
```

Fields in this output:

```csv
ISO8601_Timestamp,cluster_name,attribute_name,value,attr_id,cluster_id,endpoint_id,IEEE,manf,attr_type
```

### Example, read attribute value from cache in HA state

This example reads the raw temperature value from cache into a home state
attribute value.

The purpose of this example is to get the unrounded reported value from a
temperature sensor.

A battery powered temperature sensor is often sleepy and doing a real
attribute read may need many tries.

So this technique allows reading the value from the attribute cache. It
does not use the attribute cache database table, but tries to get the value
from the in-memory cache.

When `use_cache` is 2, an actual read will be executed if the attribute is
not in cache.

```yaml
action: zha_toolkit.attr_read
data:
  ieee: sensor.temperature_chambre_x_temperature_2
  cluster: 1026
  attribute: 0
  use_cache: true
  state_id: sensor.temperature_chambre_x_temperature_2
  state_attr: raw_degc
  # When defined, the read attribute is converted using this template string
  # before writing it to the state.
  # Note that no curly braces should be used here!
  state_value_template: value/100
```

For a real use case, see the example
[danfoss_ally_remote_temperature_min_delay.yaml](blueprints/danfoss_ally_remote_temperature_min_delay.yaml)
where the automation attempts to read the temperature from the Zigbee cache
to get more precision (0.01°C) as ZHA rounds values to 0.1°C.

## `attr_write`: Write(/Read) an attribute value

Write an attribute value to any endpoint/cluster/attribute.

You can provide the numerical value of the attribute id, or the internal
zigpy name (string).

Before and after writing, the value is read from the attribute. If debug
logging is active, this will be visible in the `home-assistant.log`. The
last read can be written to a state.

The format/typing of the value for `attr_val` depends on the attribute
type. `uint*`, `int*` and `enum*` types can be specified as numbers, most
other types must be specified as an array of bytes or a string. If you are
not sure how to represent the value, you could do an `attr_read` first
while observing the `event_done` event to check how the `attr_val` is
returned upon read.

In the yaml example detailing the available parameters to `attr_write` it
is shown how to specify the value for an `octet_string` as an array/list.

```yaml
action: zha_toolkit.attr_write
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # The endpoint is optional,
  # when missing, attr_write will find the endpoint
  # by matching the cluster which works if there is
  # only one endpoint with that cluster.
  endpoint: 11
  cluster: 0x1706
  attribute: 0x0000
  attr_type: 0x41
  # Example of octet strings (the length is added because of attr_type)
  attr_val: [41, 33, 8, 45, 52, 46, 50, 191, 55, 57, 136, 60, 100, 102, 63]
  # Optional manufacturer Id
  # - The manufacturer should be set only for manufacturer attributes
  manf: 0x1021
  # Optional, state to write the read value to
  state_id: sensor.test
  # Optional, state attribute to write the value to, when missing: writes state itself
  state_attr: option
  # Optional, when true, allows creating the state (if not the state must exist)
  allow_create: true
  # You can set the next events to use as a trigger.
  # The event data has the result of the command (currently attr_read, attr_write)
  event_success: my_read_success_trigger_event
  event_fail: my_read_fail_trigger_event
  event_done: my_read_done_trigger_event
  # Settings for attr_write
  # Read attribute before writing it (defaults to True)
  read_before_write: true
  # Read attribute after writing it (defaults to True)
  read_after_write: true
  # Write attribute when the read value matches (defaults to False)
  write_if_equal: false
```

In case a ZCL Array type needs to be written, `attr_val` must be provided
as a raw sequence of bytes. You are responsible to generate a sequence that
complies with the ZCL spec.\
The following example illustrates the configuration of Ubisys C4 (section
7.8.5.2 "InputActions Attribute" example in
[the device manual](https://www.ubisys.de/wp-content/uploads/ubisys-c4-technical-reference.pdf)):

```yaml
action: zha_toolkit.attr_write
data:
  ieee: 00:1f:ee:00:00:aa:aa:aa
  endpoint: 232
  cluster: 64512
  attribute: 1
  attr_type: 0x48
  # For the array type (type 0x48):
  #  - The first byte is the type of items.  here 65 or 0x41: octet str.
  #  - The second and third byte compose the length (little endian)
  #    So here: `4, 0` is 0x0004, so four octet strings the array.
  #  - All the octet strings in this example have a length of 6.
  attr_val: [65, 4, 0, 6, 0, 13, 1, 6, 0, 2, 6, 1, 13, 2, 6, 0, 2, 6, 2, 13, 3, 
        6, 0, 2, 6, 3, 13, 4, 6, 0, 2]
  read_before_write: false
  read_after_write: false
  use_cache: false
```

The packet above, decoded with tshark/wireshark, results in:

```plaintext
ZigBee Cluster Library Frame, Command: Write Attributes, Seq: 40
    Frame Control Field: Profile-wide (0x00)
        .... ..00 = Frame Type: Profile-wide (0x0)
        .... .0.. = Manufacturer Specific: False
        .... 0... = Direction: Client to Server
        ...0 .... = Disable Default Response: False
    Sequence Number: 40
    Command: Write Attributes (0x02)
    Attribute Field
        Attribute: Unknown (0xfde8)
        Data Type: Array (0x48)
        Elements Type: Octet String (0x41)
        Elements Number: 4
        Element #1, Octets: 00:0d:01:06:00:02
            Octet String: 00:0d:01:06:00:02
        Element #2, Octets: 01:0d:02:06:00:02
            Octet String: 01:0d:02:06:00:02
        Element #3, Octets: 02:0d:03:06:00:02
            Octet String: 02:0d:03:06:00:02
        Element #4, Octets: 03:0d:04:06:00:02
            Octet String: 03:0d:04:06:00:02

Decrypted ZigBee Payload (45 bytes) - only Array related data is shown:
0000                                         48 41 04   @........(...HA.
0010  00 06 00 0d 01 06 00 02 06 01 0d 02 06 00 02 06   ................
0020  02 0d 03 06 00 02 06 03 0d 04 06 00 02            .............
```

This example uses the symbolic name of the attribute and automatic endpoint
selection.

```yaml
action: zha_toolkit.attr_write
data:
  ieee: button.fictious_model_dcd14224_identify
  cluster: 0
  attribute: location_desc
  attr_val: My Location
```

A more complex example using HA's templating feature can be found below.\
Each call will increment the previous target temperature by 0.5 degrees
(increment by 50 in Zigbee's unit) up to 22.50 degrees. It then restarts
from 20 degrees.\
On the first call (when the state is not set yet), the setpoint temperature
is 21.5 degrees.

The toolkit implements a read after each write (it is not disabled by the
`read_after_write` parameter in this example), so it will write the
temperature value to the state `sensor.tgt_temperature`.

A template is evaluated before calling the service. The `read_before_write`
read cannot influence the attribute to write during the same service call,
even though it updates the attribute. The read before write could still be
useful if you want to track updates in history graphs for instance.

This example also uses the attribute name, not the attribute id.

Tries is set to 3 to cope with some uncommon communication issues.

```yaml
action: zha_toolkit.attr_write
data:
  ieee: entity.my_thermostat_entity
  cluster: 0x201
  attribute: occupied_heating_setpoint
  attr_val: "{% set t = states('sensor.tgt_temperature') %}{{ [(t|int+50) % 2300,2000]|max
    if is_number(t) else 2150 }}"
  state_id: sensor.tgt_temperature
  allow_create: true
  read_before_write: false
  tries: 3
  fail_exception: true
```

### `expect_reply`: Fire-and-forget writes to sleeping devices

By default, `attr_write` expects a reply from the device
(`expect_reply: true`). When writing to battery-powered devices that sleep
most of the time, the write may time out because the device is not
listening.

Set `expect_reply: false` to send the write without waiting for a response:

```yaml
action: zha_toolkit.attr_write
data:
  ieee: 00:1f:ee:00:00:aa:aa:aa
  endpoint: 1
  cluster: 64529
  attribute: 24606
  attr_type: 72
  attr_val: [32, 12, 0, 1, 1, 0, 3, 7, 1, 1, 0, 1, 2, 174, 31]
  read_before_write: false
  read_after_write: false
  expect_reply: false
```

**Behavior when `expect_reply: false`:**

- The write is sent fire-and-forget; no reply is awaited.
- If the device is asleep, the Zigbee radio stack (ZHA core) may report a
  `DeliveryError` (e.g. `ZIGBEE_DELIVERY_FAILED`). This is expected — the
  message could not be delivered because the device was not listening.
- When `expect_reply: false`, `DeliveryError` is logged at **DEBUG** level
  instead of ERROR, since the delivery failure is anticipated. The service
  call itself does not raise an exception.
- The write may still not reach the device. There is no guaranteed delivery
  with `expect_reply: false` — it is up to the device to wake up and
  receive the message during its next poll interval.

## Binding related

The default list of binding clusters is currently as follows:

- in clusters:
  - 0x0006 - OnOff
  - 0x0008 - Level
  - 0x0300 - Color Control
- out clusters:
  - 0x0402 - Temperature

### `bind_ieee`: Bind matching cluster to another device

Bind all available default and matching clusters from `ieee` to
`command_data` on all endpoints.\
Binds to the coordinator if `command_data` is not set or 0.\
By default only binds cluster types in the internal list, i.e. OnOff, Level
and Color Control clusters.

The cluster must exist on both devices, except when the coordinator is the
target.

If you set the `cluster`, you can bind another cluster type and only that
cluster will be bound (both in and out clusters).

Use `binds_get` to verify that the configuration worked.

It is possible to attempt binding specific endpoints between `ieee` and
`command_data`.\
The endpoint for `ieee` (source) can be provided by `endpoint`.\
If it is not specified then all endpoints on `ieee` are considered.\
Endpoint for `command_data` (destination) can be provided by
`dst_endpoint`. If it is not specified then all endpoints on `command_data`
are considered, and the first one that matches cluster-wise will be picked.

```yaml
action: zha_toolkit.bind_ieee
data:
  ieee: entity.my_thermostat_entity
  # Optional, when not set or 0, bind to the coordinator.
  command_data: 00:12:4b:00:22:08:ed:1a
  # Optional, if you want to bind a cluster not internally selected.
  cluster: 0x0006
  # Optional: source endpoint (for ieee)
  endpoint: 2
  # Optional: destination endpoint (for command_data)
  dst_endpoint: 3
```

### `binds_get`: Get binding table from the device

Get the bindings from the device.\
Listen to the event, or enable debug and check the log to get the
information.

```yaml
action: zha_toolkit.binds_get
data:
  ieee: 00:15:8d:00:04:7b:83:69
  # Optional number of tries for each sub-request,
  # useful for sleepy devices
  tries: 100
  event_done: event_binds_get_done
```

### `binds_remove_all`: Remove all device to device bindings

Remove all bindings from the device.\
This internally fetches all the existing bindings (`binds_get` service) and
requests the device to remove them.

```yaml
action: zha_toolkit.binds_remove_all
data:
  ieee: entity.my_thermostat_entity
  # Optional - only remove binding to device
  command_data: 00:12:4b:00:01:6a:41:0c
  # Optional - name of generated event when done
  event_done: zhat_event
  # Optional - Endpoint or list of endpoints for which to remove bindings
  # endpoint: [20, 30]
  # Optional - Cluster or list of clusters for which to remove bindings
  # cluster: [0x0006, 0x0300]
  # Optional
  tries: 100
```

#### Response and event data

The `event_done` event and the service response for `binds_remove_all`
contain the generic fields described in [Response data](#response-data) and
[Events](#events) (`ieee_org`, `ieee`, `command`, `command_data`,
`start_time`, `errors`, `params`, `success`, `replies`) plus a
command-specific `result` object.

- `ieee_org` is the `ieee` parameter as passed (e.g. an entity id), and
  `ieee` is the resolved IEEE address of the source device.
- `command_data` is the target reference as passed (e.g. the target entity
  id or IEEE address), or `null` when all bindings are removed.
- `replies` contains the raw ZDO replies received from the device.
- `success` is `true` when no bindings were skipped. The number of removed
  bindings does not affect it. It is only `false` when unsupported bindings
  were skipped.

`result` groups the bindings by outcome:

- `removed`: bindings that were successfully removed from the device.
- `skipped`: bindings that could not be removed (e.g. an unsupported
  address mode). Their presence makes `success` `false`.
- `ignored`: bindings that were intentionally left untouched.

Each entry in those lists is a dict with the source endpoint, the cluster,
and the destination:

```json
{
  "src": "00:15:8d:00:04:7b:83:69",
  "src_ep": 1,
  "cluster_id": "0x0006",
  "dst": {
    "addrmode": 3,
    "dst_ieee": "00:12:4b:00:01:6a:41:0c",
    "dst_ep": 1
  }
}
```

For a group-addressed binding, `dst` contains `addrmode: 1` and `group`
instead:

```json
{
  "src": "00:15:8d:00:04:7b:83:69",
  "src_ep": 1,
  "cluster_id": "0x0006",
  "dst": {
    "addrmode": 1,
    "group": "0x1234"
  }
}
```

The real target IEEE of each binding is available per entry as
`result.*[].dst.dst_ieee`, so an automation can compare the target it
intended to unbind against the `removed`/`skipped` lists. A full `result`
example:

```json
"result": {
  "removed": [
    {
      "src": "00:15:8d:00:04:7b:83:69",
      "src_ep": 1,
      "cluster_id": "0x0006",
      "dst": {
        "addrmode": 3,
        "dst_ieee": "00:12:4b:00:01:6a:41:0c",
        "dst_ep": 1
      }
    }
  ],
  "skipped": [],
  "ignored": []
}
```

### `unbind_coordinator`: Remove all bindings to the coordinator

Remove all bindings from the device to the coordinator. Typically, on
device initialization Home Assistant sets up bindings with the main
clusters so that it is informed about state changes.

This command will use `binds_remove_all` and set the coordinator's ieee
address as the `command_data` parameter automatically. You do not have to
find the address yourself.

```yaml
action: zha_toolkit.unbind_coordinator
data:
  ieee: entity.my_thermostat_entity
  # Optional - name of generated event when done
  event_done: zhat_event
  # Optional - Endpoint or list of endpoints for which to remove bindings
  # endpoint: [20, 30]
  # Optional - Cluster or list of clusters for which to remove bindings
  # cluster: [0x0006, 0x0300]
  # Optional
  tries: 100
```

## `conf_report`: Configure reporting

Set the minimum and maximum delay between two reports and set the level of
change required to report a value (before the maximum delay is expired).

This example configures Temperature reporting on a SonOff SNZB-02
(eWeLink/TH01). On some devices you (may) need to press the button on the
thermometer just after requesting the command (it is a sleepy device and
does not wake up often). With a temperature sensor, it may be more
appropriate to use a high temperature rise to force it to report the
temperature, which allows ZHA to send the configuration.

After the configuration succeeded, the minimum delay was actually 20 s,
which is likely the measurement period itself. The changes were reported
when they exceeded 0.10 degrees C.

For sleepy devices, you can add the `tries` parameter, which will retry
until the device confirms (with success or error).

```yaml
action: zha_toolkit.conf_report
data:
  ieee: 00:12:4b:00:23:b3:da:a5
  # Optional endpoint, when missing will match cluster
  # endpoint: 1
  cluster: 0x402
  attribute: 0x0000
  min_interval: 60
  max_interval: 300
  reportable_change: 10
  # Optional manufacturer
  #manf: 0x1204
  # Optional number of configuration attempts
  tries: 3
  # You can set the next events to use as a trigger.
  # The event data has the result of the command (currently attr_read, attr_write)
  event_success: my_conf_success_trigger_event
  event_fail: my_conf_fail_trigger_event
  event_done: my_conf_done_trigger_event
```

Example of data available in the event report.

```json
{
  "event_type": "my_conf_done_trigger_event",
  "data": {
    "ieee": "00:12:4b:00:24:42:d1:dc",
    "command": "conf_report",
    "start_time": "2022-01-16T21:56:21.393322+00:00",
    "params": {
      "cmd_id": null,
      "endpoint_id": 1,
      "cluster_id": 513,
      "attr_id": 0,
      "attr_type": null,
      "attr_val": null,
      "min_interval": 60,
      "max_interval": 300,
      "reportable_change": 10,
      "dir": null,
      "manf": null,
      "tries": 3,
      "expect_reply": true,
      "args": [],
      "state_id": "sensor.test",
      "state_attr": null,
      "allow_create": true,
      "event_success": "my_conf_success_trigger_event",
      "event_fail": "my_conf_fail_trigger_event",
      "event_done": "my_conf_done_trigger_event",
      "read_before_write": true,
      "read_after_write": true,
      "write_if_equal": false
    },
    "result_conf": [
      [
        {
          "status": 0,
          "direction": null,
          "attrid": null
        }
      ]
    ]
  },
  "origin": "LOCAL",
  "time_fired": "2022-01-16T21:56:28.248353+00:00",
  "context": {
    "id": "596b9ba7b29d76545295881ea73c5708",
    "parent_id": null,
    "user_id": null
  }
}
```

## `conf_report_read`: Read configured reporting

Read the report configuration of a cluster.

```yaml
action: zha_toolkit.conf_report_read
data:
  ieee: 00:12:4b:00:23:b3:da:a5
  # Optional endpoint, when missing will match cluster
  # endpoint: 1
  cluster: 0x402
  attribute: 0x0000
  # Optional manufacturer
  #manf: 0x1204
  event_done: my_conf_read_done_trigger_event
```

Example result (partial event data) where the min and max reporting
intervals are provided, as well as the reportable change:

```json
{
  "result_conf": [
    {
      "cluster": "Metering",
      "cluster_id": "0x0702",
      "attr_id": "0x0000",
      "direction": 0,
      "type": "0x25",
      "min_interval": 1,
      "max_interval": 300,
      "reportable_change": 1,
      "status": 0
    }
  ]
}
```

## `scan_device`: Scan a device/Read all attribute values

`scan_device` generates a report of the discovered clusters, attributes,
values and commands, if the device implements this feature.

This can help you in discovering what you can configure on your device and
what the values are at some point in time.

If the device does not fully support the discovery features, you could
still write a script that would try to read the attributes that you want to
poke using `attr_read`.

The result of the scan is written to the `scan` directory located in the
configuration directory of Home Assistant (`config/scan/*_result.txt`).

The result is also added to the event data in the `event['data']['scan']`
field which is also available in the response data.

```yaml
action: zha_toolkit.scan_device
data:
  ieee: 00:12:4b:00:22:08:ed:1a
  # Optional: endpoint to scan, when missing: all known endpoints
  # endpoint: 1
  # Optional: endpoints to scan, when missing: all known endpoints
  endpoint: [1, 2]
  # Optional: tries  Default:3 higher is useful for sleepy devices
  tries: 100
```

Scan using the entity name:

```yaml
action: zha_toolkit.scan_device
data:
  ieee: light.tz3000_odygigth_ts0505a_12c90efe_level_light_color_on_off
```

## `zdo_scan_now`: Do a topology scan

Runs `topology.scan()`.

```yaml
action: zha_toolkit.execute
data:
  command: zdo_scan_now
```

## Join & Network presence related

### `handle_join`: Handle join - rediscover device

You may want to try
[`misc_reinitialize`](#misc_reinitialize-reinitialize-device) as
`handle_join` will not redo any joining step that already completed.

```yaml
action: zha_toolkit.execute
data:
  # Address of the device that joined
  ieee: 00:12:4b:00:22:08:ed:1a
  command: handle_join
  # NWK address of device that joined (must be exact)
  command_data: 0x604e
```

### `misc_permit`: Permit joining with pairing events

`misc_permit` opens or closes the permit-to-join window (issue #234).

- `zha_toolkit_pairing_started`: the window opened, with its duration.
- `zha_toolkit_device_joined`: a device joined, with its IEEE and NWK.
- `zha_toolkit_pairing_stopped`: the window closed, with the join list.

The `zha_toolkit_pairing_stopped` event lists the devices that joined. Each
joined device also fires `zha_toolkit_device_joined` immediately.

```yaml
action: zha_toolkit.misc_permit
data:
  # Optional: router to permit joining through (coordinator by default)
  ieee: 00:12:4b:00:22:08:ed:1a
  # Duration in seconds (default 60, 0 closes the window)
  command_data: 60
```

A new call while a window is open restarts the window and the lists. Use
`command_data: 0` to close the window on demand.

### `misc_reinitialize`: Reinitialize device

`misc_reinitialize` is a pretty dirty (white-hat) hack to reinitialize a
device by making zigpy think the device is not initialized, and then
requesting an initialization.

This goes further than `handle_join`, which does not reinitialize much when
the device is already set up in zigpy.

`misc_reinitialize` sets several device attributes to None and False so
that the zigpy initialization code will proceed with initialization.

```yaml
action: zha_toolkit.misc_reinitialize
data:
  # Reference of the device that should be reinitialized
  ieee: 00:12:4b:00:22:08:ed:1a
```

### `misc_reinterview`: Re-interview device (ZHA "Reconfigure")

`misc_reinterview` is the service equivalent of the **Reconfigure** button
on the ZHA device page. Zigpy rediscovers the device's endpoints, clusters
and model info, then swaps the device in place. ZHA reacts to the
`device_reinterviewed` event zigpy emits and re-establishes the bindings
and attribute reporting, exactly as it does for the button.

Use it when a device still reports but no longer accepts commands. ZHA then
shows it as available, with a fresh `last_seen` and a ticking LQI. In that
state, the inbound path works while the outbound one is broken.

Compared to the neighbouring commands:

- `handle_join` does almost nothing on an already-initialized device.
- `misc_reinitialize` clears device attributes in place to force
  re-initialization, so a failed rediscovery leaves the device stripped.
  `misc_reinterview` discovers into a shadow device and only replaces the
  existing one **once discovery has succeeded**, keeping the old device on
  failure.
- `rejoin` makes the device leave and rejoin. `misc_reinterview` never asks
  the device to leave, so its NWK, its entity ids and everything
  referencing them survive.

```yaml
action: zha_toolkit.misc_reinterview
data:
  # Reference of the device that should be re-interviewed
  ieee: 00:12:4b:00:22:08:ed:1a
```

Zigpy does not raise when a re-interview fails: it logs a warning and emits
`device_reinterview_failure`. It also returns early when a re-interview or
an initialization is already running, or while an OTA is in progress. So
this command reports whether the device was actually replaced in
`event_data`:

```yaml
result: true   # the device was re-interviewed and swapped
result: false  # nothing changed, see the log for the reason
```

Requires a zigpy version that provides `Device.reinterview()`. The command
fails with a clear error on older versions.

### `reconfigure`: Reconfigure device (ZHA "Reconfigure" action)

`reconfigure` is the action/automation-callable equivalent of the
**Reconfigure** button (device action) on the ZHA device page (issue #311).
It does the same zigpy re-interview as
[`misc_reinterview`](#misc_reinterview-re-interview-device-zha-reconfigure)
and reports in `event_data.result` whether the device was actually
replaced.

```yaml
action: zha_toolkit.reconfigure
data:
  # Reference of the device that should be reconfigured
  ieee: 00:12:4b:00:22:08:ed:1a
```

### `leave`

Send Leave Request to the device.

```yaml
action: zha_toolkit.leave
data:
  # Reference of the device that should be reinitialized
  ieee: 00:12:4b:00:22:08:ed:1a
  # (Parent ) IEEE address (router) that removes the device (required).
  command_data: 00:12:4b:00:01:6a:41:0c
```

### `rejoin`

Send Rejoin Request to the device (=Leave with Rejoin).

```yaml
action: zha_toolkit.rejoin
data:
  # Reference of the device that should be rejoined
  ieee: 00:12:4b:00:22:08:ed:1a
  # Optional, device that will accept joining.
  command_data: 00:12:4b:00:10:00:1d:1a
```

### `zdo_join_with_code`

Currently for `bellows` (EZSP) radio types.

```yaml
action: zha_toolkit.zdo_join_with_code
data:
  # Reference of the device that allows the join
  ieee: 00:12:4b:00:22:08:ed:1a
  # The code to be used in the join
  code: Joining Code
```

## `zcl_cmd`: Send a Cluster command

Allows you to send a cluster command. Also accepts command arguments.

Note:\
There is also the official core service `zha.issue_zigbee_cluster_command`.
You may want to use that instead if it suits your needs.\
The `zha_toolkit` version allows lists of bytes as arg parameters, and has
a hack to allow "Add Scene". It is also easier to adapt than the core that
has thorough release procedures and is not as easily modifiable as a
`custom_component`.

```yaml
action: zha_toolkit.zcl_cmd
data:
  # Device IEEE address - mandatory
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # Command id - mandatory
  cmd: 0
  # Cluster id - mandatory
  cluster: 1006
  # Endpoint - mandatory
  endpoint: 111
  # Optional: direction (0=to in_cluster (default), 1=to out_cluster),
  dir: 0
  # Optional: expect_reply  (default=true - false when 0 or 'false')
  expect_reply: true
  # Optional: manf - manufacturer - default : None
  manf: 0x0000
  # Optional: tries - default : 1
  tries: 1
  # Optional (only add when the command requires it): arguments (default=empty)
  args: [1, 3, [1, 2, 3]]

```

### `zcl_cmd` Example: Send `on` command to an OnOff Cluster.

```yaml
action: zha_toolkit.zcl_cmd
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  cmd: 1
  cluster: 6
  endpoint: 11
```

### `zcl_cmd` Example: Send `off` command to an OnOff Cluster

```yaml
action: zha_toolkit.execute
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  command: zcl_cmd
  cmd: 0
  cluster: 6
  endpoint: 11
```

### `zcl_cmd` Example: "Store Scene"

```yaml
action: zha_toolkit.execute
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  command: zcl_cmd
  cmd: 4
  cluster: 5
  endpoint: 11
  args: [2, 5]
```

### `zcl_cmd` Example: "Recall Scene"

```yaml
action: zha_toolkit.execute
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  command: zcl_cmd
  cmd: 5
  cluster: 5
  endpoint: 11
  args: [2, 5]
```

Results in (sniffed):

```raw
ZigBee Cluster Library Frame
    Frame Control Field: Cluster-specific (0x01)
        .... ..01 = Frame Type: Cluster-specific (0x1)
        .... .0.. = Manufacturer Specific: False
        .... 0... = Direction: Client to Server
        ...0 .... = Disable Default Response: False
    Sequence Number: 94
    Command: Recall Scene (0x05)
    Payload
        Group ID: 0x0002
        Scene ID: 0x05
```

### `zcl_cmd` Example: "Add Scene"

This example shows that you can provide a list of bytes for an argument:

```yaml
action: zha_toolkit.execute
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  command: zcl_cmd
  cmd: 0
  cluster: 5
  endpoint: 11
  args:
    - 2
    - 5
    - 2
    - Final Example
    # Two bytes of cluster Id (LSB first), length, attribute value bytes
    #   repeat as needed (inside the list!)
    - [0x06, 0x00, 1, 1]
```

sniffed as:

```raw
ZigBee Cluster Library Frame
    Frame Control Field: Cluster-specific (0x01)
        .... ..01 = Frame Type: Cluster-specific (0x1)
        .... .0.. = Manufacturer Specific: False
        .... 0... = Direction: Client to Server
        ...0 .... = Disable Default Response: False
    Sequence Number: 76
    Command: Add Scene (0x00)
    Payload, String: Final Example
        Group ID: 0x0002
        Scene ID: 0x05
        Transition Time: 2 seconds
        Length: 13
        String: Final Example
        Extension Set: 06000101
```

### `zcl_cmd` Example: Pass keyword arguments

`kwargs` allows passing arbitrary keyword arguments to the underlying ZHA
cluster command handler. This enables, for instance, sending an IR remote
code to the cluster command handler in the Tuya TS1201 quirk (see
https://github.com/zigpy/zha-device-handlers/blob/fd90c398bd746df22a5cd55e53cd3134fbd7e009/zhaquirks/tuya/ts1201.py#L125).

```yaml
action: zha_toolkit.zcl_cmd
metadata: {}
data:
  ieee: switch.ir_blaster_switch
  cluster: 57348
  cmd: 2
  kwargs:
    code: BXcjrhE/AuATAQF+BuAVA8AB4Acn4AMBQBvgBwFAE8ADB92ZdyPMCD8C
```

### `zcl_cmd` Example: Send a command to a group

The `group` parameter sends the command to a group instead of `ieee`.

The group is a group id, a group name, or a ZHA group entity id.

Example: send `off` to cluster `6` command `0` of group `0x0012`:

```yaml
service: zha_toolkit.zcl_cmd
data:
  group: 0x0012
  cluster: 6
  cmd: 0
```

A group has no endpoint: the command is sent to the group address.

The group request returns a default success response.

## Group related services

### `add_group`

Add a group on the endpoint (or all endpoints).

```yaml
action: zha_toolkit.add_group
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # Group Id
  command_data: 0x0021
  # Optional endpoint
  endpoint: 1
  event_done: zha_done
```

### `get_groups`

Get the groups defined on the endpoint (or all endpoints)

```yaml
action: zha_toolkit.get_groups
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # Optional endpoint
  endpoint: 1
  # Optional event
  event_done: zha_done
```

### `remove_group`

Remove a group defined on the endpoint (or all endpoints)

```yaml
action: zha_toolkit.remove_group
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # Group Id
  command_data: 0x0021
  # Optional endpoint
  endpoint: 1
  # Optional event
  event_done: zha_done
```

### `remove_all_groups`

```yaml
action: zha_toolkit.remove_all_groups
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # Optional endpoint
  endpoint: 1
  # Optional event
  event_done: zha_done
```

### `add_to_group`

Similar to `add_group` but uses another method internally.

```yaml
action: zha_toolkit.add_to_group
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # Group Id
  command_data: 0x0021
  # Optional endpoint
  endpoint: 1
  # Optional event
  event_done: zha_done
```

### `remove_from_group`

Similar to `remove_group` but uses another method internally.

```yaml
action: zha_toolkit.remove_from_group
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # Group Id
  command_data: 0x0021
  # Optional endpoint
  endpoint: 1
  # Optional event
  event_done: zha_done
```

### `get_zll_groups`

Get groups on Zigbee Light Link cluster (uses `get group identifiers`)

```yaml
action: zha_toolkit.get_zll_groups
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # Optional endpoint
  endpoint: 1
  # Optional event
  event_done: zha_done
```

## EZSP/Bellows

`ezsp` refers to the `EmberZNet Serial Protocol` provided by Silicon Labs.
`bellows` refers to the library providing the interface between `zigpy` and
`ezsp` compatible Zigbee solutions.

This section lists the commands that are used specifically with the
`bellows` library.

The following commands are not documented:

- `ezsp_add_key`
- `ezsp_clear_keys`
- `ezsp_get_config_value`
- `ezsp_get_ieee_by_nwk`
- `ezsp_get_keys`
- `ezsp_get_policy`
- `ezsp_get_token`
- `ezsp_get_value`
- `ezsp_set_channel`
- `ezsp_start_mfg`

### `ezsp_backup`: Backup ezsp/bellows network data

:warning: Under test

Used to transfer to another coordinator later, backup or simply get network
key and other info.

The output is written to
`{custom_component_dir}/local/nwk_backup{command_data}.json`.

You can use the blueprint to set up a daily backup:
[![Open your Home Assistant instance and show the blueprint import dialog with the Daily backup blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2Fmdeweerd%2Fzha-toolkit%2Fdev%2Fblueprints%2Fbackup.yaml).

The backup name follows the format `nwk_backup{command_data}.json`.

```yaml
action: zha_toolkit.ezsp_backup
data:
  # Optional command_data, string added to the basename.
  # With this example the backup is written to `nwk_backup_20220105.json`
  command_data: _20220105
```

## ZNP related (TI Zigbee Radio)

ZNP stands for "Zigbee Network Processor" and refers to the network layer
provided by TI's Zigbee solutions. `zigpy-znp` refers to the plugin/library
that provides the layer that interfaces `zigpy` with the ZNP radio.

This section lists the services that specifically target ZNP processors.

### `znp_nvram_backup`: Backup ZNP NVRAM data

The output is written to the customization directory as
`local/nvram_backup.json` when `command_data` is empty or not provided.
When `command_data` is provided, it is added just after nvram_backup.

Note: currently under test.

```yaml
action: zha_toolkit.execute
data:
  command: znp_nvram_backup
  # Optional command_data, string added to the basename.
  # With this example the backup is written to `nvram_backup_20220105.json`
  command_data: _20220105
```

### `znp_nvram_restore`: Restore ZNP NVRAM data

Will restore ZNP NVRAM data from `local/nvram_backup.json` where `local` is
a directory in the `zha_toolkit` directory.

Note: currently under test.

For safety, a backup of the current NVRAM data is made before restoring
`local/nvram_backup.json`. The backup name follows the format
`local/nvram_backup_YYYYmmDD_HHMMSS.json`.

```yaml
action: zha_toolkit.znp_nvram_restore
```

### `znp_nvram_reset`: Reset ZNP NVRAM data

Will reset the ZNP NVRAM data.

Note: currently under test.

For safety, a backup of the current NVRAM data is made before the reset.
The backup name follows the format
`local/nvram_backup_YYYYmmDD_HHMMSS.json`.

```yaml
action: zha_toolkit.znp_nvram_reset
```

### `znp_backup`: Backup ZNP network data

Used to transfer to another ZNP key later, backup or simply get network key
and other info.

The output is written to the customization directory as
`local/nwk_backup.json` when `command_data` is empty or not provided. When
`command_data` is provided, it is added just after "nwk_backup".

You can use the blueprint to set up a daily backup:
[![Open your Home Assistant instance and show the blueprint import dialog with the ZNP Daily backup blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2Fmdeweerd%2Fzha-toolkit%2Fdev%2Fblueprints%2Fbackup_znp.yaml).

The backup name follows the format `nwk_backup{command_data}.json`.

```yaml
action: zha_toolkit.znp_backup
data:
  # Optional command_data, string added to the basename.
  # With this example the backup is written to `nwk_backup_20220105.json`
  command_data: _20220105
```

### `znp_restore`: Restore ZNP network data

Will restore network data from `local/nwk_backup.json` where `local` is a
directory in the `zha_toolkit` directory.

Note: currently under test.

For safety, a backup is made of the current network before restoring
`local/nwk_backup.json`. The backup name follows the format
`local/nwk_backup_YYYYmmDD_HHMMSS.json`.

A typical use for this is when you migrate from one key to another.

The procedure should be:

1. Backup using the `znp_backup` command in the `zha_toolkit` service.
   Verify that the `nwk_backup.json` file is generated in the `local`
   directory.
2. 1. Remove the original Coordinator from your system (e.g., remove the
      USB key, ...).
   2. Insert the new Coordinator.
   3. *Only when migrating to a Coordinator with different port/serial
      path/socket.*\
      Remove/Disable the ZHA Integration from Home Assistant.\
      The alternative is to modify HA’s config file directly to update the
      current integration’s serial path and baudrate
   4. Copy the zigbee.db file (for backup).\
      Moving/renaming it should not be needed. If you Move or Rename the
      `zigbee.db` the Entity name are lost after the restore (which impacts
      your automations, UI, etc).
3. 1. Restart Home Assistant.
   2. Enable/Add the ZHA Integration to Home Assistant (needed if you
      disabled or removed the ZHA integration in step 2.iii.)
4. Restore using the `znp_restore` command.\
   (If you used a custom file name for the backup then make sure you copy
   it to `nwk_backup.json`).
5. Check the logs (currently the `pre_shutdown` call failed for the first
   successful test, but that is not critical).
6. Restart HA
7. Check that everything is still ok after HA has restarted.

**NOTES :**

- Devices may take a while to rejoin the network as the Zigbee
  specification requires them to "back-off" in case of communication
  problems.
- You may speed up the process by power cycling devices.
- Devices may not be instantly responsive because the Zigbee mesh needs to
  be recreated (try the `zdo_scan_now` command to speed that up).

(See the
[Home Assistant Community Forum](https://community.home-assistant.io/t/zha-custom-service-to-send-custom-zha-commands-extra-functions/373346/33)
for a success story.)

```yaml
action: zha_toolkit.execute
data:
  command: znp_restore
  # Optional:
  #  command_data = Counter_increment (for tx).
  #                 defaults to 2500
  command_data: 2500
```

## Miscellaneous

### `backup`: Backup the coordinator

The backup service starts a backup of the coordinator by calling upon
`znp_backup` or `ezsp_backup`.

It supplies a radio independent service for backups.

```yaml
action: zha_toolkit.backup
data:
  # Optional command_data, string added to the basename.
  # With this example the backup is written to `nwk_backup_20220105.json`
  command_data: _20220105
```

### `misc_settime`: Set attributes of a Time Cluster

Sets the time and DST configuration for a Time Cluster from HA's current
time and default timezone.

The TimeStatus attribute is not set. You likely need to set it to 2
(synchronized).

Before and after writing, the attributes are read from the cluster and
available in the event data, unless options disable these reads.

```yaml
action: zha_toolkit.misc_settime
data:
  ieee: 5c:02:72:ff:fe:92:c2:5d
  # The endpoint is optional - by default the endpoint containing the Time Cluster
  endpoint: 11
  # You can set the next events to use as a trigger.
  # The event data has the result of the command (currently attr_read, attr_write)
  event_success: my_read_success_trigger_event
  event_fail: my_read_fail_trigger_event
  event_done: my_read_done_trigger_event
  # Settings for attr_write
  # Read attribute before writing it (defaults to True)
  read_before_write: true
  # Read attribute after writing it (defaults to True)
  read_after_write: true
```

### `ota_notify` - Download/Trigger Device FW update

`ota_notify` helps you update the firmware of a Zigbee device without
restarting Home Assistant. It can use the already available firmware
images, or download them using
[Koenkk/zigbee-OTA](https://github.com/Koenkk/zigbee-OTA)'s list and
resources. It also notifies the device that it should issue a request to be
updated, which launches the update process.

`OTA` is the acronym for "Over the Air" and we implicitly add "update" or
"upgrade".

You must have configured the
[otau_directory](https://github.com/zigpy/zigpy/wiki/OTA-Device-Firmware-Updates).
This is where ZHA/zigpy looks for firmware images, and where downloaded
firmware images will be placed.

`ota_notify` will indicate to the device that an update is available. The
device will then request this update from the coordinator (in this case
zigpy).

Before it notifies the device, `ota_notify` will request all image
providers to update the list of available images. By default, this is only
done on startup. When you add a new image to your local directory, you
would have to restart HA. The same applies when a new update is available
from a third party. With `ota_notify`, no restart is required.

For details on how to setup your images sources, check the
[zigpy wiki section](https://github.com/zigpy/zigpy/wiki/OTA-Device-Firmware-Updates#enabling-ota-updates).
Also read about the possibilities to enable logging, and about devices that
require to be re-associated.

To trigger the OTA update, use `ota_notify` instead. The debug log is
useful to check the update progress or indication that no update is
available.\
When the update starts, be patient: it can take a while.

```yaml
action: zha_toolkit.ota_notify
data:
  # Reference of the device that should be notified about an update.
  # Using one of the entity/sensor names is so much easier!
  ieee: sensor.lixee_zlinky_tic_00000000_electrical_measurement
  # Optional, when true download images from info at https://github.com/Koenkk/zigbee-OTA
  download: true
  # Optional, directory to write OTA files to (default: same as ZHA configuration)
  path: /config/zb_ota
```

### `zha_devices`: Device Information to Event or CSV or Script variable

Get Device information as event data or in a CSV file.

You can select the data fields in the CSV and the event data through the
command_data parameter. If you do not give a list, a default list is used
for the CSV file. All available data is then supplied in the devices field
of the event data.

You also get this data in the 'devices' field of the generated events which
allows you to get information about endpoints and services as well.

```yaml
action: zha_toolkit.zha_devices
data:
  # Optional: Device to report on, by default all devices are in the report
  ieee: sensor.my_zha_sensor
  # Optional list of fields to write to the CSV, all non-list fields by default.
  command_data: [name, ieee, rssi, lqi]
  # Optional, field the list is sorted by (example: sort by signal strength)
  csvlabel: rssi
  csvout: ../www/devices.csv
  # Optional: JSON file to write devices data to - located in /config/json/...
  json_out: zha_devices.json
  # Optional: Add timestamp to Filename of JSON file. Defaults to False.
  json_timestamp: true
  event_done: zha_devices
```

The above should write the CSV to the www directory, so it is available at
`INSTANCEURL/local/devices.csv` and you could add a button to your UI for
downloading:

```yaml
type: button
name: Devices CSV File
tap_action:
  action: url
  url_path: /local/devices.csv
```

See [script_use_zha_devices.yaml](examples/script_use_zha_devices.yaml) to
see how you can loop over the device list provided in the event data.

See
[script_use_zha_devices_response.yaml](examples/script_use_zha_devices_response.yaml)
for a method available since Home Assistant 2023.7 that avoids the
complexity of event_data by using the response from the zha-toolkit
service.

See [script_set_last_seen.yaml](examples/script_set_last_seen.yaml) for an
example that uses the `zha_devices` response data to set the `last_seen`
attribute on all entities of ZHA end devices.

### `register_services`: Reregister ZHA-Toolkit services

The services may have evolved after an update of the code. Calling
`register_services` reloads the `services.yaml` file, which defines the
options available in the UI interface, as well as the internal structures
that define the validation rules for the parameters.

Most of the time this operation is done automatically (when upgrading
through the Marketplace), but during development no version or file change
may be detected, and a manual update may be needed for testing or for
accessing updated interfaces.

```yaml
action: zha_toolkit.register_services
```

### `ha_set_state` - Update HA state

Set/update any Home Assistant state.

```yaml
action: zha_toolkit.ha_set_state
data:
  fail_exception: true
  state_id: sensor.mysensor
  attr_val: 10
  # optional Parameters
  state_attr: some_attribute
  allow_create: true
  # When defined, the read attribute is converted using this template string
  # before writing it to the state.
  # Note that no curly braces should be used here!
  state_value_template: value + 2
  csvout: set_state.csv
  csvlabel: Example reason
```

`state_value_template` is a template(-like) expression that is interpreted
where `attr_val` is available as `value` and `attr_value`. This a template
expression without the curly parentheses (`{{ }}`). If the curly
parentheses are used, the expression would be expanded before the zha
service code is entered which is incompatible with this functionality.

This is not strictly a `zha` specific tool, but useful in some scripting
situations.

See [script_set_last_seen.yaml](examples/script_set_last_seen.yaml) for an
example that uses `ha_set_state` to set the `last_seen` attribute on the
entities of ZHA end devices.

### `misc_energy_scan`: Perform an energy scan

Scan Zigbee channels for congestion level. The value is a percentage from
zero to 100, where a lower value means less congestion.

This does not work with all coordinators. It was observed to work with a TI
CC2530.

```yaml
action: zha_toolkit.execute
data:
  command: misc_energy_scan
  # Optional: CSV file to write attribute to - located in /config/csv/...
  csvout: energy_scan.csv
```

The values can vary quite a bit between scans. You can create helpers to
store results which will allow you to see trends via the History tab. The
example automation below runs each hour:

```yaml
  - id: zigbee_energy_scan
    alias: Zigbee Energy Scan
    mode: single
    triggers:
      - trigger: time_pattern
      # Matches every hour at 17 minutes past the hour
        minutes: 17
    actions:
      - action: zha_toolkit.execute
        data:
          command: misc_energy_scan
        response_variable: scan
      - repeat:
          for_each: [11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 
                26]
          sequence:
            - action: input_number.set_value
              target:
                entity_id: input_number.zigbee_energy_channel_{{ repeat.item }}
              data:
                value: "{{ scan['energy_scan'][repeat.item] | round }}"
```

Creating 16 input_number helpers can be tedious. ZHA recommends only
channels 15, 20, and 25 be used. Alternatively you can create just three
helpers and reduce the for_each list to only those three channels.

## User method

You can add your own Python commands in `local/user.py`. Your file is
reloaded on each call and will survive updates because it is inside the
`local` directory.

Example of `user_test` that has the expected method signature, but just
prints that it is executed:

```python
import logging

LOGGER = logging.getLogger(__name__)


async def user_test(app, listener, ieee, cmd, data, service, params, event_data):
    LOGGER.debug(f"User test called")
```

The service call to execute it looks like this:

```yaml
action: zha_toolkit.execute
data:
  command: user_test
```

You are free to reuse the parameters already available for the other
commands. If you add your own, you will need to parse them yourself from
`service.data`. You can check out `utils.py/extractParams` to look for
ideas, and you can examine the other methods to see how you can use ZHA.

This helps you develop your own custom tool. You can propose it for
inclusion in the `zha-toolkit` when it is ready and of potential use to
others.

## Manufacturers

### Tuya

Tuya is a
[member of the Zigbee Alliance](https://zigbeealliance.org/member/tuya-global-inc/)
and deviates from the Zigbee specifications.

These commands help fix some of that.

#### `tuya_magic` - Tuya Magic spell

This was labelled the
[standard tuya "magic spell"](https://github.com/Koenkk/zigbee2mqtt/issues/9564#issuecomment-1051123722)
as it makes most Tuya devices work normally.

Currently, only the "read" part is implemented. If needed, a
`super_magic_spell` can be added to also execute the write procedure.

It has to be done using the "execute" command. It is not implemented as a
searchable service.

```yaml
action: zha_toolkit.execute
data:
  command: tuya_magic
  ieee: light.tz3000_dbou1ap4_ts0505a_level_light_color_on_off
```

# Credits/Motivation

This project was forked from
[Adminiuga/zha_custom](https://github.com/Adminiuga/zha_custom) where the
"hard tricks" for providing services and accessing ZHA functions were
implemented/demonstrated. The original code owners were
[dmulcahey](https://github.com/dmulcahey) and
[Adminiuga](https://github.com/adminiuga).

The znp and ezsp backup core code is work originally created by @puddly,
available either in the official `zigpy/zigpy_znp` repository or in the
`puddly/bellows` fork.

The initial purpose of this fork was mainly to add custom attribute writes,
custom reporting and more binding possibilities.

The structure was then updated to comply with the Home Assistant
Marketplace (formerly HACS). This way, the component can be easily added to
a Home Assistant setup.

# License

The license is the same as for Home Assistant, which contains the ZHA
component. The original `zha_custom` repository does not mention a license.

# Contributing

See [Contributing.md](Contributing.md).
