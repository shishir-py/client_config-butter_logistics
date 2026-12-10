function getProcessedFiles() {
  function getCleanUrl(url = '') {
    return url.split('?')[0];
  }

  function normalizeFileName(fileName = '') {
    return fileName
      .toLowerCase()
      .replace(/\.[^.]+$/, '')
      .replace(/[^a-z0-9]/g, '');
  }

  const pageCount = _.get(
    data,
    'generated.get_page_count.all_files',
    []
  );

  const deriveResults = _.get(
    data,
    'generated.derive_index_confidence.data',
    []
  );

  const splitResults = _.get(
    data,
    'generated.old_split_doc.result',
    []
  );

  const deriveMap = _.keyBy(
    deriveResults,
    item => getCleanUrl(_.get(item, 'file_url', ''))
  );

  const splitMap = {};

  splitResults.forEach(result => {
    const file = _.get(result, 'all_files.0');

    if (!file) {
      return;
    }

    const originalUrl =
            _.get(file, 'original_file_url') ||
            _.get(file, 'file_url', '');

    const urlKey = getCleanUrl(originalUrl);

    const splitBaseName = _.get(file, 'file_name', '').split('___')[0];

    const nameKey = normalizeFileName(splitBaseName);
    const mapKey = urlKey || nameKey;

    if (!splitMap[mapKey]) {
      splitMap[mapKey] = {
        original_filename: _.get(file, 'original_filename', ''),
        file_url: _.get(file, 'file_url', ''),
        is_splittable: true,
        reorder_as: [],
      };
    }

    splitMap[mapKey].reorder_as.push({
      file_type: _.get(file, 'file_type', 'other'),
      page_order: _.get(file, 'page_order', []),
      confidence: _.get(file, 'average_confidence_score', 1),
    });
  });

  const confidenceData = pageCount
    .map(file => {
      const rawFileName = _.get(file, 'file_name', '');

      const urlKey = getCleanUrl(
        _.get(file, 'file_url', '')
      );

      const baselineName = rawFileName.includes('___')
        ? rawFileName.split('___')[0]
        : rawFileName;

      const nameKey = normalizeFileName(baselineName);

      let isFromOldSplit = false;

      let matchedData =
            splitMap[urlKey] || splitMap[nameKey];

      if (matchedData) {
        isFromOldSplit = true;
      } else {
        matchedData =
          deriveMap[urlKey] || deriveMap[nameKey];
      }

      if (!matchedData) {
        return null;
      }

      const totalPage = _.get(file, 'page_count', 0);

      const reOrder = _.get(
        matchedData,
        'reorder_as',
        []
      );

      const reOrderCopy = _.cloneDeep(reOrder);

      for (let i = reOrderCopy.length - 1; i >= 0; i--) {
        const pageOrder = reOrderCopy[i].page_order;

        if (!pageOrder || !pageOrder.length) {
          continue;
        }

        if (pageOrder[0] >= totalPage) {
          reOrderCopy.splice(i, 1);
          continue;
        }

        if (
          pageOrder[pageOrder.length - 1] >= totalPage
        ) {
          const diff = Math.abs(
            pageOrder[pageOrder.length - 1] +
            1 -
            totalPage
          );

          reOrderCopy[i].page_order = pageOrder.slice(
            0,
            pageOrder.length - diff
          );
        }
      }

      const resolvedFileName =
              isFromOldSplit &&
              matchedData.original_filename
                ? matchedData.original_filename
                : rawFileName;

      return {
        file_name: resolvedFileName,
        file_url:
          _.get(matchedData, 'file_url') ||
          _.get(file, 'file_url', ''),
        is_splittable: true,
        reorder_as: reOrderCopy,
      };
    })
    .filter(Boolean);

  const sameFilenameCount = _.groupBy(
    confidenceData,
    item => _.get(item, 'file_name', '')
  );

  return confidenceData.map((item, index) => {
    const originalName = _.get(item, 'file_name', '');

    const isDuplicate =
            (sameFilenameCount[originalName] || []).length > 1;

    const newFileName = isDuplicate
      ? originalName.replace(
        /\.(.*)$/,
        `_${index}.$1`
      )
      : originalName;

    return {
      ...item,
      file_name: newFileName,
    };
  });
}
