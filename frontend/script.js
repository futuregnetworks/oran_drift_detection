import { InfluxDB, flux, Point } from 'https://unpkg.com/@influxdata/influxdb-client-browser@1.33.0/dist/index.browser.mjs';
//import Chart from 'https://cdn.jsdelivr.net/npm/chart.js/auto';
//import ChartDataLabels from 'https://cdn.jsdelivr.net/npm/chartjs-plugin-datalabels';
//import { InfluxDB, flux, Point } from 'https://unpkg.com/@influxdata/influxdb-client-browser@1.33.0/dist/index.browser.mjs';
//import Chart from 'https://cdn.jsdelivr.net/npm/chart.js/auto';
//import ChartDataLabels from 'https://cdn.jsdelivr.net/npm/chartjs-plugin-datalabels';

const WINDOW_SIZE = 5;
const RMSE_THRESHOLD = 4500;
const FLAG_VTH = 3;
const TW = 2;
const POLL_INTERVAL = 1000;
const CFG = window.APP_CONFIG || {};
const INFLUXDB_QUERY_URL = CFG.INFLUXDB_URL;
const INFLUXDB_TOKEN = CFG.INFLUXDB_TOKEN;
const INFLUXDB_ORG = CFG.INFLUXDB_ORG || "primary";
let modelname = "driftmodel5to10"
let baseUrl = `http://${CFG.AIMLFW_IP}:30969`
const KSERVE_PRED_URL = `http://${CFG.AIMLFW_IP}:30969/predict/${modelname}`;
const TM_RETRAIN_URL = `http://${CFG.AIMLFW_IP}:32002/ai-ml-model-training/v1/training-jobs`;
//----------------------------------------------------------------------UI-----------------------------------------------------------------------------------------
        // Register the DataLabels plugin
const ctx = document.getElementById('liveChart').getContext('2d');
const chartConfig = {
  type: 'line',
  data: {
    labels: [], // e.g. timestamps or indices
    datasets: [
      {
        label: 'Actual',
        data: [],
        borderColor: 'blue',
        fill: false,
      },
      {
        label: 'Predicted',
        data: [],
        borderColor: 'red',
        borderDash: [5, 5],
        fill: false,
      },
    ],
  },
  options: {
    responsive: true,
    animation: false,
    scales: {
      x: {
        display: true,
        title: { display: true, text: 'Time' },
      },
      y: {
	min:0,
	max: 30000,
        display: true,
        title: { display: true, text: 'Value' },
      },
    },
  },
};
const liveChart = new Chart(ctx, chartConfig);
function addDataPoint(actualValue, predictedValue, label) {
  if (liveChart.data.labels.length > 20) {
    // Limit to 50 points, remove oldest
    liveChart.data.labels.shift();
    liveChart.data.datasets[0].data.shift();
    liveChart.data.datasets[1].data.shift();
  }

  liveChart.data.labels.push(label);
  liveChart.data.datasets[0].data.push(actualValue);
  liveChart.data.datasets[1].data.push(predictedValue);

  liveChart.update();
}
let count =0;
//----------------------------------------------------------------------UI-------------------------------------------------------------------------------------------
let lastActuals = [];
let realtimeActuals = [];
let activetraining = false;

function calculateRMSE(yTrue, yPred) {
    // Returns RMSE as per the original logic (square root of squared error)
    return Math.sqrt(Math.pow(yPred - yTrue, 2));
}

function driftDetection(pd, ad, WS, TW, RMSE_th, flag_uth) {
    let RMSE_save = [];
    let flags = [];
    // Reshape ad similar to Python (each element to a 1-element array if needed)
    ad = ad.map(val => Array.isArray(val) ? val : [val]);
    //console.log("ad: ",ad)
    let count = 0;

    for (let l = 1; l <= TW; l++) {
        let pw = pd.slice(WS * (l - 1), WS * l);
        let aw = ad.slice(WS * (l - 1), WS * l);

        for (let i = 0; i < WS; i++) {
            let RMSE_w = calculateRMSE(aw[i][0], pw[i][0]);
            RMSE_save.push(RMSE_w);
            if (RMSE_w > RMSE_th) {
                flags.push(1);
                count += 1;
            } else {
                flags.push(0);
            }
        }
    }
    let flagged_proportion = count / TW;
    // Prints for illustration; remove or replace with logs as needed
    console.log("Flag: ", flags);
    let my_list_floats = RMSE_save.map(x => parseFloat(x));
    console.log("RMSE: ", my_list_floats);
    let drift_flag = flagged_proportion > flag_uth ? 1 : 0;
    return {driftFlag:drift_flag,rmseValues:RMSE_save, flags};
}


// function driftTypeAnalysis(rmses, flags, TW) {
//     let w_limit = TW;
//     let sequences = [];
//     let count = 0;
//     for (let i = 0; i < flags.length; i++) {
//         let f = flags[i];
//         if (f === 1) {
//             count += 1;
//         } else {
//             if (count >= w_limit) {
//                 let seq = [];
//                 for (let j = i - count; j < i; j++) {
//                     seq.push(j);
//                 }
//                 sequences.push(seq);
//             }
//             count = 0;
//         }
//     }
//     // Handle the case where a sequence ends at the end of the array
//     if (count >= w_limit) {
//         let seq = [];
//         for (let j = flags.length - count; j < flags.length; j++) {
//             seq.push(j);
//         }
//         sequences.push(seq);
//     }
//     let drift_kind = "Sudden";
//     for (let seq of sequences) {
//         let seg_rmses = seq.slice(-w_limit).map(idx => rmses[idx]);
//         // Check if all seg_rmses are strictly increasing
//         let isIncremental = true;
//         for (let k = 0; k < seg_rmses.length - 1; k++) {
//             if (seg_rmses[k] >= seg_rmses[k + 1]) {
//                 isIncremental = false;
//                 break;
//             }
//         }
//         if (isIncremental) {
//             drift_kind = "Incremental";
//             break;
//         }
//     }
//     return drift_kind;
// }

function driftTypeAnalysis(rmses, flags, TW) {
    let w_limit = 6; // Or compute from LeadTime/SLA/WS parameters
    let count = 0;
    let rmse_temp = [];
    for (let i = 0; i < flags.length; i++) {
        if (flags[i] === 1) {
            count += 1;
            rmse_temp.push(rmses[i]);
        } else {
            count = 0;
            rmse_temp = [];
        }
        if (count === w_limit) {
            if (isStrictlyIncreasing(rmse_temp)) {
                return "Incremental";
                
            } else {
                return "Sudden";
               
            }
        }
    }
    return "Sudden";
}

function isStrictlyIncreasing(arr) {
    for (let i = 0; i < arr.length - 1; i++) {
        if (arr[i] >= arr[i + 1]) {
            return false;
        }
    }
    return true;
}
/*  async function fetchActuals(limit=10) {
    const fluxQuery = flux`
      from(bucket: "RTData2")
        |> range(start: -10m)
        |> filter(fn: (r) => r._measurement == "driftmetricss" and r._field == "Ul_Throughput")
        |> sort(columns: ["_time"], desc: true)
        |> limit(n: ${limit})
    `;

    const queryApi = new InfluxDB({
      url: INFLUXDB_QUERY_URL,
      token: INFLUXDB_TOKEN,
    }).getQueryApi(INFLUXDB_ORG);
    let i=0;
    const values = [[0],[0],[0],[0],[0],[0],[0],[0],[0],[0]];
  await new Promise((resolve, reject) => {
    queryApi.queryRows(fluxQuery, {
      next(row, tableMeta) {
        values[i++] = row[5];
        realtimeActuals.push(parseInt(row[5]));
      },
      error(error) {
        console.error('Query failed: ', error);
        reject(error);
      },
      complete() {
        //console.log('');
        resolve(); // Resolves the promise
      }
    });
  });
   return values;
 }*/

async function fetchActuals(limit=10) {
    if (typeof limit !== "number" || limit <= 0) {
        throw new Error("Limit must be a positive integer.");
    }
    // Use appropriate base URL; for same-origin calls you can just use `/`
    const url = `${baseUrl}/get-recent-actuals/${limit}`;
    try {
        const response = await fetch(url);
        if (!response.ok) {
            throw new Error(`HTTP error! Status: ${response.status}`);
        }
        const data = await response.json();
        return data.actuals;
    } catch (err) {
        console.error("Failed to fetch recent actuals:", err);
        throw err;
    }
}

async function fetchPredictions(instances) {
  let response = await fetch(`http://${CFG.AIMLFW_IP}:30969/predict/${modelname}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({signature_name: "serving_default", instances: [instances]})
  });
  if (!response.ok) throw new Error("Failed to fetch predictions");
  let json = await response.json();
  return json.predictions.flat();
}

async function triggerRetrain() {
  activetraining = true;	
  const worker = new Worker('retrain.js');

 worker.onerror = function(event) {
    console.error("An error occurred in the retrain worker:");
    console.error("Message:", event.message);
    console.error("File:", event.filename);
    console.error("Line:", event.lineno);
    worker.terminate();
    setRetrainStatus("Idle");
    activetraining = false;
  };
worker.onmessage = (e) => {
  const message = e.data;
    
  switch (message.type) {
    case "retrain-started":
      setRetrainStatus("Retraining...");
      console.log(`Retrain job started: ${message.jobId}`);
      break;
    case "retrain-status":
      console.log(`Retrain status: ${message.status}`);
      break;
    case "model-url":
      console.log(`New model URL: ${message.modelUrl}`);
      break;
    case "deploy-started":
      console.log(`Deployment started: ${message.message}`);
      break;
    case "deploy-status":
      console.log(`Deployment status: `, message.status);
      break;
    case "completed":
      console.log("Retrain and deploy completed");
      worker.terminate();
      setRetrainStatus("Idle");
      activetraining = false;
      break;
    case "error":
      console.error("Error:", message.error);
      worker.terminate();
      setRetrainStatus("Idle")
      activetraining = false;
      break;
  }
}
  worker.postMessage({
    AIMLFW_IP: CFG.AIMLFW_IP,
    MODEL_NAME: "rtdata1",
    MODEL_VERSION: "1",
    FEATUREGROUP_NAME: "retrainData2",
    MODEL_DEPLOYMENT_NAME: modelname,
    KSERVE_NAMESPACE: "kserve-test",
    KSERVE_YAML_PATH: "./kserve.yaml"
  });
}

function setRetrainStatus(text) {
  document.getElementById("retrain-status").innerText = text;
  //document.getElementById("trigger-retrain").disabled = (text === "Retraining...");
}

async function pushWindowToDB(newActuals) {
  const url = `http://${CFG.AIMLFW_IP}:30969/push-actuals`;
try{
  const payload = {
    new_actuals: newActuals
  };

    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Server responded with status ${response.status}: ${errorText}`);
    }

    const responseData = await response.json();
    console.log('Success:', responseData);
    return responseData;

  } catch (error) {
    console.error('Error sending new actuals:', error);
    throw error;
  }
}

async function dataCollection(noOfSample){
  
  let retrainingdata = await fetchActuals(noOfSample);
	    
  console.log(`realtimeActuals should ${noOfSample} :`,retrainingdata)
	await pushWindowToDB(retrainingdata);
  triggerRetrain();
}


async function monitor() {

while(true){
  let newActuals = [];
  try {
    newActuals = await fetchActuals(10);
    //console.log(realtimeActuals.length , ' = ', WINDOW_SIZE * TW, ' = ',realtimeActuals.length < (WINDOW_SIZE * TW))
    if (newActuals.length < (WINDOW_SIZE * TW)){console.log('Not enough data yet');continue;}
    console.log('-------------------------------------------------------')
    //console.log('JSON.stringify(lastActuals)',JSON.stringify(lastActuals),'JSON.stringify(newActuals)',JSON.stringify(newActuals))
    if (JSON.stringify(lastActuals) === JSON.stringify(newActuals)) {console.log("Not new data yet");lastActuals=newActuals;continue;}
    
    document.getElementById("actuals").innerHTML = `<ul class="array-container">${newActuals.map((ele) => `<li>${ele[0]}</li>`)}</ul>`
    //document.getElementById("actuals").innerText = JSON.stringify([...newActuals]);
    
    //var transformedArray = realtimeActuals.map(element => [element]);
    //console.log("modified",transformedArray.reverse())
    //let reversedLastActuals = lastActuals.reverse();
    console.log(newActuals)
    const preds = await fetchPredictions(newActuals);
    console.log("preds :", preds)
    const averageprediction = preds.reduce((sum, current) => sum + current, 0) / preds.length;
    const label = new Date().toLocaleTimeString();
    addDataPoint(newActuals[newActuals.length-1][0], averageprediction, label);
    document.getElementById("predictions").innerHTML = `<ul class="array-container">${preds.map((ele) => `<li>${ele}</li>`)}</ul>`
    const newpreds = preds.map(el => [el])
    const { driftFlag, rmseValues, flags } = driftDetection(
      newpreds,
      newActuals,
      WINDOW_SIZE,
      TW,
      RMSE_THRESHOLD,
      FLAG_VTH
    );
    

    if (driftFlag) {
      let kind = driftTypeAnalysis(rmseValues, flags, TW);
      console.log("drift : ",kind)
      document.getElementById("drift-result").innerHTML =
        `<span class="detected">Drift detected! Type: ${kind}</span><br/>` +
        `RMSE values: ${rmseValues.map(r => r.toFixed(2)).join(", ")}<br/>` +
        `Flags: ${flags.join(", ")}`;

      if (kind === "Sudden" && !activetraining) {
	    console.log("kind == Sudden and activetraining = false")
      activetraining = true;
      let noOfSample = 1200;
      setRetrainStatus("Collection data....")
      setTimeout(() => dataCollection(noOfSample),noOfSample*1000)
	    //await new Promise(r => setTimeout(r,noOfSample*1000))
	    //let retrainingdata = await fetchActuals(noOfSample);
	    //let secondtransformedArray = realtimeActuals.map(element => [element]);
      //await new Promise(r => setTimeout(r,100000))
	    //console.log(`realtimeActuals should ${noOfSample} :`,retrainingdata)
	    //await pushWindowToDB(retrainingdata);
        //triggerRetrain();
      
      
      }
      else if(kind === "Incremental"){
	if(modelname === "driftmodel20to25") {modelname = "driftmodel5to10";/*setRetrainStatus("Model changed");setTimeout(setRetrainStatus("Idle"),800);*/}
	else if(modelname === "driftmodel5to10") {modelname = "driftmodel20to25";/*setRetrainStatus("Model changed");setTimeout(setRetrainStatus("Idle"),800);*/}
      }
    } else {
      document.getElementById("drift-result").innerHTML = `<span class="no-drift">No drift detected.</span>`;
    }
  } catch (e) {
    console.error("Monitor error:", e);
    document.getElementById("drift-result").innerText = "Error fetching data or predictions.";
  }
  lastActuals = newActuals
  newActuals = []
  await new Promise(r => setTimeout(r,1000))
  console.log("--------------------------------------------------------")
 }
}

monitor();
//setInterval(monitor, 1000)

//document.getElementById("trigger-retrain").onclick = triggerRetrain;
