function execute() {
  const splitDoc = _.get(data, 'generated.split_doc.data');
  return splitDoc.map(i => {
    if (_.get(i.all_files)) {
      i.all_files.sort((a, b) => {
        return (parseInt(a.page_start) - parseInt(b.page_start));
      });
    };
    return i;
  });
}
