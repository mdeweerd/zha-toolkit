## Read Attributes from Basic Cluster to CSV and state

(Note: scripts can be called as a service)

- `script_read_basic_cluster.yaml`:\
  Script to add to HA (Configuration > Scripts):
- `service_call_read_basic_cluster.yaml`:\
  Example of service call.\
  ![image](images/service_basic_cluster.png)
- Values in state:\
  ![image](images/state_basic_cluster.png)
- Values in CSV:

```csv
2022-02-17T18:27:35.646226+00:00,Basic,zcl_version,3,0x0000,0x0000,1,60:a4:23:ff:fe:91:fc:9a,
2022-02-17T18:27:35.797180+00:00,Basic,app_version,80,0x0001,0x0000,1,60:a4:23:ff:fe:91:fc:9a,
2022-02-17T18:27:35.934612+00:00,Basic,stack_version,0,0x0002,0x0000,1,60:a4:23:ff:fe:91:fc:9a,
2022-02-17T18:27:36.071951+00:00,Basic,hw_version,1,0x0003,0x0000,1,60:a4:23:ff:fe:91:fc:9a,
2022-02-17T18:27:36.212760+00:00,Basic,manufacturer,_TZ3000_dbou1ap4,0x0004,0x0000,1,60:a4:23:ff:fe:91:fc:9a,
2022-02-17T18:27:36.352902+00:00,Basic,model,TS0505A,0x0005,0x0000,1,60:a4:23:ff:fe:91:fc:9a,
2022-02-17T18:27:36.488601+00:00,Basic,date_code,,0x0006,0x0000,1,60:a4:23:ff:fe:91:fc:9a,
```

## Configure temperature reports by TRV or Thermometer

(Note: scripts can be called as a service)

- `script_TRV_setTemperatureReporting.yaml`:\
  Script to configure a TRV to report every 5 minutes or when temperature
  changed by 0.2°C.
- `script_Thermometer_setReporting.yaml`:\
  Script to configure a Thermometer to report every 5 minutes or when
  temperature changed by 0.2°C.

## Set the `last_seen` attribute on ZHA end device entities

- `script_set_last_seen.yaml`:\
  Automation that loops every 5 seconds over the ZHA devices (using
  `zha_devices` with `response_variable`) and sets the `last_seen`
  attribute on every entity of each end device with `ha_set_state`.\
  Based on the automation shared in
  [issue #223](https://github.com/mdeweerd/zha-toolkit/issues/223).

## Download firmware from different sources.

See `fetchOTAfw.sh` for instructions. The download functionality is now
integrated in
[ota_notify](https://github.com/mdeweerd/zha-toolkit#ota_notify) which is
more selective. If you choose to use the script, you still need to trigger
the OTA update (which can be done using ota_notify).

## FW resources

- LEDVANCE/OSRAM: https://update.ledvance.com/firmware-overview
