async function execute() {
  return { result: payload.result, error: false, message: '' };
  if (payload.with_merge_result === 'true') {
    return { result: payload.result, error: false };
  }

  if (payload.skip_reformat) {
    return { result: payload.result, error: false, message: '' };
  }

  const manifest = await model.DataManifest.findOne({ type: 'DocumentCode' });
  const docCodeDictionary = await model.DataDictionary.find({ data_manifest_id: manifest._id, automation_customer_id: '6a1d1b460515b30026d539e1' }).lean();
  const customerFileType = docCodeDictionary.reduce((acc, curr) => {
    acc[curr.key] = curr.value.customer_code;
    return acc;
  }, {})


  //  const result = (payload.result || []).map((data) => ({
  const result = (payload.split_data.data || []).map((data) => ({

    ...data,
    all_files: (data.all_files || []).map((file) => ({
      ...file,
      file_type: file.original_file_type ? file.file_type : (customerFileType[file.file_type] || 'IMIS'),
      file_name: file.original_file_type ? file.file_name : _.replace(file.file_name, file.file_type, customerFileType[file.file_type] || 'IMIS'),
      original_file_type: file.file_type
    }))
  }))
  //  const input = _.get(payload, 'result', []);
  const input = _.get(payload, 'split_data.data', []);

  if (input.length !== 0) {
    const errorChecker = input.some(item => {
      if (!item.all_files || item.all_files.length === 0) return false;

      return item.all_files.some(file => file.error === "true" || file.error === true);
    });

    if (errorChecker === true) {
      return { result, error: true };
    } else {
      return { result, error: false };
    }
  } else {
    return { result, error: false };
  }
}
