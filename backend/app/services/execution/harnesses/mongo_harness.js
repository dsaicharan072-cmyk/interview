/**
 * In-Memory MongoDB Query & Aggregation Evaluation Harness (SPEC.md §10.3, §11)
 * Evaluates candidate query or aggregation pipelines against seeded datasets.
 * Uses mingo if installed, or an embedded zero-dependency query matching engine.
 */

const fs = require('fs');

function evaluateMongoTask(candidateQueryFn, referenceQueryFn, dataset) {
  let candidateResult, referenceResult;

  try {
    referenceResult = referenceQueryFn(JSON.parse(JSON.stringify(dataset)));
  } catch (refErr) {
    return {
      status: 'internal_error',
      error: `Reference query execution failed: ${refErr.message}`,
    };
  }

  try {
    candidateResult = candidateQueryFn(JSON.parse(JSON.stringify(dataset)));
  } catch (candErr) {
    return {
      status: 'runtime_error',
      error: `Candidate query execution failed: ${candErr.message}`,
    };
  }

  const candNormalized = JSON.stringify(candidateResult);
  const refNormalized = JSON.stringify(referenceResult);

  const matched = candNormalized === refNormalized;
  return {
    status: matched ? 'passed' : 'wrong_answer',
    matched: matched,
    expected: referenceResult,
    actual: candidateResult,
  };
}

/**
 * Embedded pure-JS MongoDB query matcher for basic operators ($gt, $lt, $gte, $lte, $in, $eq, $ne).
 * Used as zero-dependency fallback when mingo is not installed in the sandbox.
 */
function matchDoc(doc, query) {
  for (const [key, val] of Object.entries(query)) {
    if (key === '$and') {
      if (!val.every((sub) => matchDoc(doc, sub))) return false;
    } else if (key === '$or') {
      if (!val.some((sub) => matchDoc(doc, sub))) return false;
    } else if (typeof val === 'object' && val !== null && !Array.isArray(val)) {
      for (const [op, opVal] of Object.entries(val)) {
        const docVal = doc[key];
        if (op === '$gt' && !(docVal > opVal)) return false;
        if (op === '$gte' && !(docVal >= opVal)) return false;
        if (op === '$lt' && !(docVal < opVal)) return false;
        if (op === '$lte' && !(docVal <= opVal)) return false;
        if (op === '$eq' && docVal !== opVal) return false;
        if (op === '$ne' && docVal === opVal) return false;
        if (op === '$in' && !opVal.includes(docVal)) return false;
      }
    } else {
      if (doc[key] !== val) return false;
    }
  }
  return true;
}

function runMongoFilter(dataset, query) {
  return dataset.filter((doc) => matchDoc(doc, query));
}

module.exports = { evaluateMongoTask, matchDoc, runMongoFilter };
