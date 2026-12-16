const express = require('express');
const { spawn } = require('child_process');
const app = express();
const cors = require('cors');
app.use(cors());

const path = require('path');
const SCRIPTS_DIR = process.env.SCRIPTS_DIR || '/home/snsrl';
const PORT = process.env.PORT || 3000;
const processMap = {};

app.get('/logs/:script', (req, res) => {
  const scripts = {
    xapp: path.join(SCRIPTS_DIR, 'xapp_script.sh'),
    cu: path.join(SCRIPTS_DIR, 'cu_script.sh'),
    du: path.join(SCRIPTS_DIR, 'du_script.sh'),
    ue: path.join(SCRIPTS_DIR, 'ue_script.sh'),
    ul: path.join(SCRIPTS_DIR, 'ulscript.sh'),
    kpimon: path.join(SCRIPTS_DIR, 'real_time_kpimon.sh')
  };
  console.log(req.params.script)
  const script = scripts[req.params.script];
  if (!script) {
    res.write(`data: Invalid script\n\n`);
    res.end();
    return;
  }
 const proc = spawn('sudo', ['bash', script], {
  detached: true,
  stdio: ['ignore', 'pipe', 'pipe']
});
proc.unref();

processMap[req.params.script] = proc;

  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');
  
  proc.stdout.on('data', data => {
    res.write(`data: ${data.toString()}\n\n`);
  });
  proc.stderr.on('data', data => {
    res.write(`data: [stderr] ${data.toString()}\n\n`);
  });
  proc.on('close', (code) => {
    res.write(`data: [done] Script exited with code ${code}\n\n`);
    res.end();
    console.log('close called')
    // Remove reference on close
    delete processMap[req.params.script];
  });
  req.on('close', () => {
    //proc.kill();
   // delete processMap[req.params.script];
  });
});

// Endpoint to stop scripts
app.post('/stop/:script', (req, res) => {
  const proc = processMap[req.params.script];
  if (proc) {
    try{
      process.kill(-proc.pid, 'SIGTERM');
      res.send('Script stopping...');
    } catch(err) {
      res.status(500).send('Error stopping script: ' + err.message);
    }
  } else {
    res.status(404).send('No running process for this script');
  }
});

app.listen(PORT, () => console.log(`Server running on port ${PORT}`));

