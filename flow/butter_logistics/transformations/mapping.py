async function execute() {
  const indexResults = _.get(payload, 'generated.index.results');

  // The operation has one mapping configuration per doc type, keyed by `file_type`.
  const configs = await model.MappingConfiguration.find(
    { operation_id: payload.operation_id }, { file_type: 1 }
  ).lean();
  const idByType = _.fromPairs(configs.map((c) => [c.file_type, String(c._id)]));

  const result = _.flatMap((payload.result || []), (data, fileIndex) =>
    (data.all_files || []).map((d, index) => {
      const extractedData = _.get(indexResults, `${fileIndex}.response.${index}.metadata`) || {};
      return {
        extracted_data: {
          "classification": d.file_type,
          "doc_type": d.file_type,
          ...extractedData,
        },
        // mapping_configuration.file_type is the doc type's slug (e.g. "arrival_notice"
        // for classification "Arrival Notice") — matches layout/map_result.json's keys.
        file_type: _.snakeCase(d.file_type),
        file_name: d.file_name,
        file_url: d.file_url,
        display_hidden_keys: ["serial_id", "indexed_date", "notified_date"],
        mapping_configuration_id: idByType[_.snakeCase(d.file_type)] || '66727d58b95d91001ef61653'
      };
    })
  );

  return { result, error: false };
}
