

// LC_PHASE12_DURABLE_CHECKPOINT_STORE_V1_BEGIN

function lcCreateDurableRecoveryStoreV1(options={}){

  const factory=options.indexedDB || globalThis.indexedDB;

  const databaseName=
    options.databaseName ||
    "linkcraftor_durable_recovery_v1";

  const storeName="checkpoints";

  let opening=null;

  const clone=value=>
    JSON.parse(JSON.stringify(value));

  function requireValue(condition,message){

    if(!condition) throw new Error(message);

  }

  function validId(value){

    return typeof value==="string" &&
      /^[A-Za-z0-9_][A-Za-z0-9_-]*$/.test(value) &&
      ![
        "default",
        "null",
        "undefined",
        "autosave_fallback_session"
      ].includes(value);

  }

  function validRevision(value){

    return value==="new" ||
      (
        typeof value==="string" &&
        /^r1-[0-9a-f]{64}$/.test(value)
      );

  }

  function scope(context){

    requireValue(
      context &&
      validId(context.workspace_id) &&
      validId(context.session_id),
      "Invalid checkpoint lifecycle"
    );

    return [
      context.workspace_id,
      context.session_id
    ];

  }

  function key(context,writer){

    requireValue(
      validId(writer),
      "Invalid checkpoint writer"
    );

    return [...scope(context),writer];

  }

  function docId(document){

    requireValue(
      document && typeof document==="object",
      "Invalid checkpoint document"
    );

    const aliases=[
      document.document_id,
      document.doc_id,
      document.docId
    ].filter(value=>value!==undefined);

    requireValue(
      aliases.length>0 &&
      aliases.every(
        value=>validId(value) && value===aliases[0]
      ),
      "Invalid document identity"
    );

    return aliases[0];

  }

  function validate(input){

    const record=clone(input);

    requireValue(
      record &&
      record.version===1 &&
      record.kind==="checkpoint",
      "Invalid checkpoint schema"
    );

    key(record,record.writer_id);

    requireValue(
      Number.isSafeInteger(record.sequence) &&
      record.sequence>0,
      "Invalid checkpoint sequence"
    );

    requireValue(
      validRevision(record.base_revision),
      "Invalid checkpoint base revision"
    );

    requireValue(
      typeof record.cache_key==="string" &&
      record.cache_key.length>0 &&
      typeof record.raw==="string",
      "Invalid recovery cache"
    );

    const cached=JSON.parse(record.raw);
    const payload=record.payload;

    requireValue(
      cached.version===2 &&
      cached.workspace_id===record.workspace_id &&
      cached.session_id===record.session_id &&
      Array.isArray(cached.docs),
      "Recovery cache identity mismatch"
    );

    requireValue(
      payload &&
      payload.workspace_id===record.workspace_id &&
      payload.session_id===record.session_id &&
      Array.isArray(payload.documents),
      "Canonical payload identity mismatch"
    );

    requireValue(
      Array.isArray(payload.imported_urls) &&
      Array.isArray(payload.draft_topics) &&
      Array.isArray(payload.decisions) &&
      payload.engine_state &&
      Array.isArray(payload.engine_state.accepted_links) &&
      Array.isArray(payload.engine_state.rejected_links) &&
      Array.isArray(payload.engine_state.manual_links),
      "Incomplete supported session snapshot"
    );

    const identifiers=payload.documents.map(docId);

    requireValue(
      new Set(identifiers).size===identifiers.length,
      "Duplicate checkpoint document identity"
    );

    requireValue(
      cached.docs.length===payload.documents.length,
      "Checkpoint document count mismatch"
    );

    for(let i=0;i<identifiers.length;i++){

      const document=payload.documents[i];
      const recovered=cached.docs[i];

      requireValue(
        docId(recovered)===identifiers[i] &&
        typeof document.html==="string" &&
        typeof document.text==="string" &&
        recovered.html===document.html &&
        recovered.text===document.text,
        "Checkpoint document content mismatch"
      );

      requireValue(
        typeof document.title==="string" &&
        typeof document.filename==="string" &&
        typeof document.ext==="string" &&
        typeof document.code==="string" &&
        document.metadata &&
        typeof document.metadata==="object" &&
        !Array.isArray(document.metadata),
        "Incomplete canonical document fields"
      );

    }

    const index=cached.currentIndex;

    requireValue(
      Number.isInteger(index) &&
      (
        identifiers.length
          ? index>=0 && index<identifiers.length
          : index===-1
      ),
      "Invalid checkpoint selection"
    );

    requireValue(
      payload.active_document_id===
        (identifiers.length ? identifiers[index] : ""),
      "Checkpoint active document mismatch"
    );

    return record;

  }

  function open(){

    if(opening) return opening;

    opening=new Promise((resolve,reject)=>{

      try{

        const request=factory.open(databaseName,1);

        let blocked=false;

        request.onupgradeneeded=()=>{

          const db=request.result;

          if(!db.objectStoreNames.contains(storeName)){

            const store=db.createObjectStore(
              storeName,
              {
                keyPath:[
                  "workspace_id",
                  "session_id",
                  "writer_id"
                ]
              }
            );

            store.createIndex(
              "scope",
              ["workspace_id","session_id"],
              {unique:false}
            );

          }

        };

        request.onblocked=()=>{

          blocked=true;

          reject(
            new Error("Checkpoint database blocked")
          );

        };

        request.onerror=()=>reject(
          request.error ||
          new Error("Checkpoint database open failed")
        );

        request.onsuccess=()=>{

          const db=request.result;

          if(blocked){

            db.close();

            return;

          }

          db.onversionchange=()=>{

            db.close();

            opening=null;

          };

          resolve(db);

        };

      }catch(error){

        reject(error);

      }

    }).catch(error=>{

      opening=null;

      throw error;

    });

    return opening;

  }

  async function transaction(mode,operation){

    const db=await open();

    return new Promise((resolve,reject)=>{

      let tx;

      try{

        tx=mode==="readwrite"
          ? db.transaction(
              [storeName],
              mode,
              {durability:"strict"}
            )
          : db.transaction([storeName],mode);

      }catch(error){

        reject(error);

        return;

      }

      let output=null;
      let failure=null;

      function fail(error){

        failure=error instanceof Error
          ? error
          : new Error(String(error));

        try{

          tx.abort();

        }catch{

          reject(failure);

        }

      }

      tx.onabort=()=>reject(
        failure ||
        tx.error ||
        new Error("Checkpoint transaction aborted")
      );

      tx.oncomplete=()=>resolve(output);

      if(
        mode==="readwrite" &&
        tx.durability!=="strict"
      ){

        fail(
          new Error("Strict durability unavailable")
        );

        return;

      }

      try{

        operation(
          tx.objectStore(storeName),

          value=>{output=value;},

          fail

        );

      }catch(error){

        fail(error);

      }

    });

  }

  async function put(input){

    // Capture an immutable copy before asynchronous work.

    const record=validate(input);

    const identity=key(record,record.writer_id);

    return transaction(
      "readwrite",

      (store,done,fail)=>{

        const request=store.get(identity);

        request.onsuccess=()=>{

          try{

            const existing=request.result;

            if(existing){

              requireValue(
                Number.isSafeInteger(existing.sequence),
                "Invalid stored checkpoint sequence"
              );

              requireValue(
                record.sequence>existing.sequence,
                "Stale checkpoint sequence"
              );

              if(existing.kind==="retired"){

                requireValue(
                  record.base_revision===
                    existing.ack_revision,
                  "Checkpoint acknowledgement mismatch"
                );

              }else{

                validate(existing);

              }

            }

            store.put(record);

            done({
              completed:true,
              durability:"strict",
              writer_id:record.writer_id,
              sequence:record.sequence,
              workspace_id:record.workspace_id,
              session_id:record.session_id,
              base_revision:record.base_revision
            });

          }catch(error){

            fail(error);

          }

        };

      }

    );

  }

  async function read(context,writer){

    const identity=key(context,writer);

    return transaction(
      "readonly",

      (store,done,fail)=>{

        const request=store.get(identity);

        request.onsuccess=()=>{

          try{

            const value=request.result;

            if(!value || value.kind==="retired"){

              done(null);

              return;

            }

            done(validate(value));

          }catch(error){

            fail(error);

          }

        };

      }

    );

  }

  async function list(context){

    const identity=scope(context);

    return transaction(
      "readonly",

      (store,done,fail)=>{

        const request=store.index("scope").getAll(
          identity
        );

        request.onsuccess=()=>{

          try{

            const values=request.result
              .filter(value=>value.kind!=="retired")
              .map(validate);

            requireValue(
              values.every(
                value=>
                  value.workspace_id===identity[0] &&
                  value.session_id===identity[1]
              ),
              "Foreign checkpoint scope"
            );

            done(values);

          }catch(error){

            fail(error);

          }

        };

      }

    );

  }

  async function retire(expected,receipt,acknowledgedPayload){

    // The caller must supply a server acknowledgement
    // already validated by the centralized autosave authority.
    // This store does not authenticate server receipts.

    const record=validate(expected);

    const identity=key(record,record.writer_id);

    requireValue(
      receipt &&
      receipt.ok===true &&
      receipt.workspace_id===record.workspace_id &&
      receipt.session_id===record.session_id &&
      receipt.previous_revision===record.base_revision &&
      validRevision(receipt.revision) &&
      receipt.revision!=="new" &&
      receipt.revision!==record.base_revision,
      "Invalid retirement acknowledgement"
    );

    requireValue(
      JSON.stringify(acknowledgedPayload)===
        JSON.stringify(record.payload),
      "Acknowledgement snapshot mismatch"
    );

    const revision=receipt.revision;

    return transaction(
      "readwrite",

      (store,done,fail)=>{

        const request=store.get(identity);

        request.onsuccess=()=>{

          try{

            const existing=request.result;

            requireValue(
              existing &&
              existing.kind==="checkpoint" &&
              existing.sequence===record.sequence &&
              JSON.stringify(existing)===
                JSON.stringify(record),
              "Checkpoint changed before retirement"
            );

            // Preserve a sequence tombstone to prevent
            // delayed writes from resurrecting retired work.

            store.put({

              version:1,
              kind:"retired",

              workspace_id:record.workspace_id,
              session_id:record.session_id,
              writer_id:record.writer_id,

              sequence:record.sequence,
              ack_revision:revision

            });

            done({
              retired:true,
              sequence:record.sequence,
              revision
            });

          }catch(error){

            fail(error);

          }

        };

      }

    );

  }

  async function close(){

    if(!opening) return;

    const db=await opening;

    db.close();

    opening=null;

  }

  return Object.freeze({
    put,
    read,
    list,
    retire,
    close
  });

}

// LC_PHASE12_DURABLE_CHECKPOINT_STORE_V1_END

