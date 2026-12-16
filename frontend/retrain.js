self.onmessage = async function(event) {
  const {
    AIMLFW_IP,
    MODEL_NAME,
    MODEL_VERSION,
    FEATUREGROUP_NAME,
    MODEL_DEPLOYMENT_NAME,
    KSERVE_NAMESPACE,
  } = event.data;

  const TRAINING_JOBS_API = `http://${AIMLFW_IP}:32002/ai-ml-model-training/v1/training-jobs`;

  try {
    // 1. Trigger retraining job
    const retrainPayload = {
      modelId: { modelname: MODEL_NAME, modelversion: MODEL_VERSION },
      training_config: {
        description: "Autoretraining-after-drift",
        dataPipeline: {
          feature_group_name: FEATUREGROUP_NAME,
          query_filter: "",
          arguments: { epochs: 450 },
        },
        trainingPipeline: {
          training_pipeline_name: "drift_Pipeline_5to10",
          training_pipeline_version: "drift_Pipeline_5to10",
          retraining_pipeline_name: "drift_Pipeline_retrain_5to10",
          retraining_pipeline_version: "drift_Pipeline_retrain_5to10",
        },
      },
      model_location: "",
    };

    const retrainResp = await fetch(TRAINING_JOBS_API, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(retrainPayload),
    });

    if (!retrainResp.ok) throw new Error("Failed to start retraining job.");

    const retrainData = await retrainResp.json();
    const jobId = retrainData.id;
    self.postMessage({ type: "retrain-started", jobId });

    // 2. Poll retraining status until finished or error
    while (true) {
      const statusResp = await fetch(`${TRAINING_JOBS_API}/${jobId}/status`);
      if (!statusResp.ok) throw new Error("Failed to get retrain status.");

      const statusData = await statusResp.json();
      const jobStatus = statusData.TRAINING_AND_TRAINED_MODEL || "";
      self.postMessage({ type: "retrain-status", status: jobStatus });

      if (jobStatus.toLowerCase() === "finished") break;
      if(Object.values(statusData).some(value => value === "FAILED")) throw new Error("Retraining job failed")
      //if (["failed", "error"].includes(jobStatus.toLowerCase())) {
      //  throw new Error("Retraining job failed");
      //}
      await new Promise(r => setTimeout(r, 3000)); // wait 30 sec before polling again
    }

    // 3. Get model URL
    const modelUrlResp = await fetch(`http://${AIMLFW_IP}:30969/model-url/${jobId}`);
    if (!modelUrlResp.ok) throw new Error("Failed to get model url.");
    const modelUrlData = await modelUrlResp.json();
    const modelUrl = modelUrlData.model_url;
    self.postMessage({ type: "model-url", modelUrl });

    // 4. Trigger deployment by posting YAML with model URL
    const deployResp = await fetch(`http://${AIMLFW_IP}:30969/kserve/deploy`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model_url: modelUrl }),
    });
    if (!deployResp.ok) throw new Error("Failed to deploy model.");
    const deployData = await deployResp.json();
    self.postMessage({ type: "deploy-started", message: deployData.message });

    // 5. Poll deployment status until ready
    while (true) {
      const statusCheckResp = await fetch(
        `http://${AIMLFW_IP}:30969/kserve/status/${MODEL_DEPLOYMENT_NAME}`
      );
      if (!statusCheckResp.ok) throw new Error("Failed to get deployment status.");
      const statusCheckData = await statusCheckResp.json();
      self.postMessage({ type: "deploy-status", status: statusCheckData });

      if (statusCheckData.ready) break;

      // Wait 20 seconds before next check
      await new Promise(r => setTimeout(r, 2000));
    }

    self.postMessage({ type: "completed" });

  } catch (error) {
    self.postMessage({ type: "error", error: error.message });
  }
};

