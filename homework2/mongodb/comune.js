// Parte comune ai file OP*.js. Ogni file si puo' lanciare da solo:
//   mongosh dms_giovani --quiet homework2/mongodb/OP3.js    mostra il risultato e salva explain/OP3.json
// Con la variabile d'ambiente HW2_MODO lo usano test_equivalenza.py e benchmark.py:
//   risultato   stampa solo il risultato in JSON, senza scrivere nulla
//   pipeline    stampa solo collezione e pipeline, che benchmark.py esegue da Python

// club che nell'homework 1 hanno national_team = true solo perche' il nome contiene "National"
const FALSE_NAZIONALI = ["Q1051147", "Q6048161"];
// rappresentative che nell'homework 1 hanno national_team = false: non sono club (elenco commentato in neo4j/connessione.py)
const SELEZIONI = ["Q3632340", "Q16848688", "Q17228", "Q1322761", "Q738846", "Q1125275", "Q910598", "Q739684"];
const nazionale = v => SELEZIONI.includes(v.club_qid) || (v.national_team && !FALSE_NAZIONALI.includes(v.club_qid));

function salvaExplain(nome, explain) {
  const fs = require("fs"), path = require("path"), cartella = path.join(__dirname, "explain");
  fs.mkdirSync(cartella, { recursive: true });
  fs.writeFileSync(path.join(cartella, `${nome}.json`), EJSON.stringify(explain, null, 1));
  print(`explain salvato in mongodb/explain/${nome}.json`);
}

function avvia({ nome, collezione, pipeline, esegui, mostra, spiega }) {
  const modo = process.env.HW2_MODO;
  if (modo === "risultato") return print("HW2_RESULT:" + EJSON.stringify(esegui(), { relaxed: true }));
  if (modo === "pipeline") return print("HW2_RESULT:" + EJSON.stringify({ collezione, pipeline: pipeline ?? null }, { relaxed: false }));
  mostra(esegui());
  if (spiega) salvaExplain(nome, spiega());
}
