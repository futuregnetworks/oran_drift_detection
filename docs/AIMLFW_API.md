# AIMLFW setup calls

Replace `<AIMLFW_HOST>` and `<INFLUXDB_TOKEN>` with your values.

## InfluxDB bucket (from inside the InfluxDB pod)
```bash
kubectl exec -it <influxdb-pod> -- influx bucket create -n userdata_5to10MB -o primary -t <INFLUXDB_TOKEN>
```
Check the last 10 points:
```bash
influx query -o primary -t <INFLUXDB_TOKEN> '
from(bucket:"userdata_5to10MB")
  |> range(start: -30d)
  |> filter(fn: (r) => r._measurement == "driftmetrics_5to10MB" and r._field == "Ul_Throughput")
  |> sort(columns: ["_time"], desc: true)
  |> limit(n: 10)'
```
The same was done for `userdata_20to25MB` / `driftmetrics_20to25MB`.

The InfluxDB admin token lives in the `my-release-influxdb` Kubernetes secret
(`kubectl get secret my-release-influxdb -o yaml`, base64-decode `admin-user-token`).

## Feature group
```bash
curl --location 'http://<AIMLFW_HOST>:32002/ai-ml-model-training/v1/featureGroup' \
  --header 'Content-Type: application/json' \
  --data '{
    "featuregroup_name": "data3",
    "feature_list": "Ul_Throughput",
    "datalake_source": "InfluxSource",
    "enable_dme": false,
    "host": "my-release-influxdb.default",
    "port": "8086",
    "dme_port": "",
    "bucket": "userdata_5to10MB",
    "token": "<INFLUXDB_TOKEN>",
    "source_name": "",
    "measured_obj_class": "",
    "measurement": "driftmetrics_5to10MB",
    "db_org": "primary"
  }'
```

## Model registration
```bash
curl --location 'http://<AIMLFW_HOST>:32006/ai-ml-model-registration/v1/model-registrations' \
  --header 'Content-Type: application/json' \
  --data '{
    "modelId": {"modelName": "HackthonModel5", "modelVersion": "1"},
    "description": "Model for predicting drifts",
    "modelInformation": {
      "metadata": {"author": "IIT Dharwad"},
      "inputDataType": "Ul_Throughput",
      "outputDataType": "Ul_Throughput"
    }
  }'
```

## Training job
Upload the pipelines first by running the notebooks in `ml-pipeline/`.
```bash
curl --location 'http://<AIMLFW_HOST>:32002/ai-ml-model-training/v1/training-jobs' \
  --header 'Content-Type: application/json' \
  --data '{
    "modelId": {"modelname": "HackthonModel5", "modelversion": "1"},
    "model_location": "",
    "training_config": {
      "description": "trainingjob for testing",
      "dataPipeline": {"feature_group_name": "data3", "query_filter": "", "arguments": {"epochs": 1}},
      "trainingPipeline": {
        "training_pipeline_name": "drift_Pipeline14",
        "training_pipeline_version": "drift_Pipeline14",
        "retraining_pipeline_name": "drift_Pipeline_retrain14",
        "retraining_pipeline_version": "drift_Pipeline_retrain14"
      }
    },
    "training_dataset": "", "validation_dataset": "", "notification_url": "",
    "consumer_rapp_id": "", "producer_rapp_id": ""
  }'
```
