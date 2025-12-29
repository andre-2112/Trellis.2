we will not deploy v3.1. you will do the following: 1) create a new set of authoritative documents, under version v4.0, COMPLETELY fixing ALL of the Critical Gaps (Gap 1, 2, 3 and 4) as well as the Important Gaps. Leave only MInor Gaps for the future. Adjust all documents and code files (handler,py - full and minimal), as well as tyesting code, to accomodate the changes. while create a new set of authoritative documents, consolidate the names into a consistent naming structure - "Trellis.2-4.0-$FILE-TITLE.md" (example: "Trellis.2-4.0-Implementation-Guide.md"). While at it, rename the "Deployment_Script" to "Deployment-Plan". 2) review all of hte new documents, looking for new gaps or inconsistencies in the architecture, in the implementation guide, the implementation plan (for claude code to execute), and the other documents. do not stop until the everything is updated, reviewed and certain. do not optimize for response speed - prioritize depth of analysis. lastly, we should have 2 handler.py files: "Trellis.2-4.0-handler-min.py" and "Trellis.2-4.0-handler-full.py".

==
1) rename all existing files in the workspace (specially previous version files), to match the new file naming convention. some filenames will currently have the version in the middle of the filename, while others at the end of the filename. analyse each filename and rename it to match the new naming convention, but keeping the original version number in the filename.

2) read all existing documents and create a single "Trellis.2-Changes.md" file, and condense all of the changes from all of the versions , described in the different documents, into this single change log file. remove from every other document, the changes for that particular version. remove no other information from the documents. 

3) create an additional document: a prompt for claude code that will provided it with all of the archtectural context, before reading and executing the deplyment plan. design the prompt so claude code optimizes for completeness and accuracy, instead of speed. ensure the claude code will not stop until true end-to-end testing if successful. ensure the deployment plan includes proper image and mask files for end to end testing - if not, generate, grab from the internet or ask me for test image files. will the rvised deployment plan and execution prompt  be enough for claude code to execute the deployment plan and test the model with inferences? if not, adjust and enhance the prompt and or the implementation plan, until it is. 

4) using the github cli, update remote github repo.

--
create new set of documents (including plans for deplyment and testing) on runpod and another set for sagemaker deployment.

