# THIS HAS BEEN EXECUTED ALREADY. DO NOTHIING realted to the following below.

1) rename all existing files in the workspace (specially previous version files), to match the new file naming convention. some filenames will currently have the version in the middle of the filename, while others at the end of the filename. analyse each filename and rename it to match the new naming convention, but keeping the original version number in the filename.

2) read all existing documents and create a single "Trellis.2-Changes.md" file, and condense all of the changes from all of the versions , described in the different documents, into this single change log file. remove from every other document, the changes for that particular version. remove no other information from the documents. 

3) create an additional document: a prompt for claude code that will provided it with all of the archtectural context, before reading and executing the deplyment plan. design the prompt so claude code optimizes for completeness and accuracy, instead of speed. ensure the claude code will not stop until true end-to-end testing if successful. ensure the deployment plan includes proper image and mask files for end to end testing - if not, generate, grab from the internet or ask me for test image files. will the rvised deployment plan and execution prompt  be enough for claude code to execute the deployment plan and test the model with inferences? if not, adjust and enhance the prompt and or the implementation plan, until it is. 

4) using the github cli, update remote github repo.


