import maya.cmds as cmds

class P_mayaRigify(object):
	def __init__(self, uiInstance):
		self.lastCtrl = None
		self.lastMultiCtrl = None
		self.joint_nameSpace = '_JNT'
		self.control_nameSpace = '_CTRL'
		self.offset_nameSpace = '_Offset'
		self.group_nameSpace = '_OffsetGRP'
		self.main_axis = 'Y'
		self.negative = False
		self.parentType = 'Parent'
		self.jointFollow = False
		self.ctrlSize = 1
		self.allCtrlRelationships = []
		self.ui = uiInstance
		self.parentedStatus = False

	def updateInputs(self):
		updatedVariables = P_mayaRigifyUI.updateUiInputValues(self.ui)


		defaultJntName = "_JNT"
		defaultCtrlName = "_CTRL"
		defaultOffsetName = "_Offset"
		defaultgroupOffsetName = "_OffsetGRP"

		self.joint_nameSpace = updatedVariables[0]
		self.control_nameSpace = updatedVariables[1]
		self.offset_nameSpace = updatedVariables[2]
		self.group_nameSpace = updatedVariables[3]
		self.main_axis = updatedVariables[4]
		self.negative = updatedVariables[5]
		self.parentType = updatedVariables[6]
		self.jointFollow = updatedVariables[7]
		self.ctrlSize = updatedVariables[8]

		if not self.joint_nameSpace.strip():
			self.joint_nameSpace = defaultJntName
		if not self.control_nameSpace.strip():
			self.control_nameSpace = defaultCtrlName
		if not self.offset_nameSpace.strip():
			self.offset_nameSpace = defaultOffsetName
		if not self.group_nameSpace.strip():
			self.group_nameSpace = defaultgroupOffsetName	

	def scaleSelectedControls(self):
		self.updateInputs()
		currentSelectedCtrls = cmds.ls(selection=True, typ='transform')
		if self.parentedStatus == False:
			for i in currentSelectedCtrls:
				if 'l_' in i:
					opositeName = str(i).replace('l_', 'r_')
					cmds.select(opositeName)
					opositeSelection = cmds.ls(selection=True, typ='transform')
					if opositeSelection:
						self.scaleCtrl(opositeSelection)
					self.scaleCtrl(i)

	def scaleCtrl(self, object):
		cmds.scale(self.ctrlSize,self.ctrlSize,self.ctrlSize, object)
		cmds.makeIdentity(object,apply=True, s=1)
		cmds.delete(object, ch=True)

	def selectAllJoints(self):
		root = cmds.ls(selection=True)
		cmds.select(root, hi=True, vis=True)
		selection = cmds.ls(selection=True)
		currentRelationship = []
		allJointRelationships = []
		for i in selection:
			currentRelationship = []
			children = cmds.listRelatives(i,c=True)
			parents = cmds.listRelatives(i, c=False, p=True)
			currentRelationship.append(i)
			if parents:
				currentRelationship.append(parents[0])
			else:
				currentRelationship.append(None)
			allJointRelationships.append(currentRelationship)
		return(allJointRelationships)

	def createAllControls(self):	
		self.updateInputs()
		allJointRelationships = self.selectAllJoints()
		for i in allJointRelationships:
			curSelection = i[0]
			parentJoint = i[1]
			
			rotateAmount = None
			current_name = None
			if self.negative == True:
				rotateAmount = 90
			else:
				rotateAmount = -90

			if self.joint_nameSpace in str(curSelection):
				current_name = str(curSelection).replace(self.joint_nameSpace,"")
				masterGroup = cmds.group(empty=True, name=current_name + self.group_nameSpace)
				locator = cmds.spaceLocator(name=current_name + self.offset_nameSpace)[0]
				ctrl = cmds.circle(name=current_name + self.control_nameSpace, radius=self.ctrlSize)[0]
				if self.main_axis == "Y":
					cmds.rotate(rotateAmount, 0, 0, ctrl)
				elif self.main_axis == "X":
					cmds.rotate(0, rotateAmount, 0, ctrl)
				elif self.main_axis == "Z":
					cmds.rotate(0, rotateAmount, 0, ctrl)
				#freeze rotations for ctrl
				cmds.makeIdentity( ctrl,apply=True, r=1)
				cmds.delete(ctrl, ch=True)
				
				cmds.parent(locator, masterGroup)
				cmds.parent(ctrl, locator)
				
				constraint = cmds.parentConstraint(curSelection, masterGroup, maintainOffset=False)
				cmds.delete(constraint)
				
				if curSelection.startswith('l_'):
					cmds.setAttr(ctrl+'.overrideEnabled', 1)
					cmds.setAttr(ctrl+'.overrideColor', 13)
					
				if curSelection.startswith('r_'):
					cmds.setAttr(ctrl+'.overrideEnabled', 1)
					cmds.setAttr(ctrl+'.overrideColor', 6)
				
				parentCtrlName = str(parentJoint).replace(self.joint_nameSpace, self.control_nameSpace)
				parentCtrl = cmds.ls(parentCtrlName)
				
				self.allCtrlRelationships.append([parentCtrl, ctrl, masterGroup,curSelection])

	def selectAllJoints(self):
		root = cmds.ls(selection=True)
		cmds.select(root, hi=True, vis=True)
		selection = cmds.ls(selection=True)
		currentRelationship = []
		allJointRelationships = []
		for i in selection:
			currentRelationship = []
			children = cmds.listRelatives(i,c=True)
			parents = cmds.listRelatives(i, c=False, p=True)
			currentRelationship.append(i)
			if parents:
				currentRelationship.append(parents[0])
			else:
				currentRelationship.append(None)
			allJointRelationships.append(currentRelationship)
		return(allJointRelationships)
	
	def findUpperarm(self):
		allJoints = self.selectAllJoints()
		for i in allJoints:
			selectedJoint = i[0]
			if 'upper_arm' in selectedJoint or 'upperarm' in selectedJoint:
				if 'l_' in selectedJoint or 'L_' in selectedJoint:
					return selectedJoint
		return None
	
	def getArmChain(self, upperArmJoint):
		armChain = [upperArmJoint]
		currentJoint = upperArmJoint

		while True:
			children = cmds.listRelatives(currentJoint, c=True, type = 'joint')
			if not children:
				break
			
			if children:
				if len(children) == 1:
					armChain.append(children[0])
					currentJoint = children[0]
				if len(children) > 1:
					break
			
			for i in children:
				if 'hand' in i.lower():
					break
		return armChain
	
	def duplicateJoints(self):
		jointNameSpace = '_JNT'
		
		upperArmJoint = self.findUpperarm()
		armChain = self.getArmChain(upperArmJoint)
		armChain_IK = []
		armChain_FK = []

		for mode in ['_IK', '_FK']:
			duplicatedRootJoint = cmds.duplicate(upperArmJoint, rc=True)[0]

			duplicatedChain = [duplicatedRootJoint]
			duplicateChildren = cmds.listRelatives(duplicatedRootJoint, ad= True, type ='joint')
			tempChain = []
			for i in duplicateChildren:
				baseName = i.rstrip('1')
				if baseName in armChain:
					tempChain.append(i)
				else:
					cmds.delete(i)
			duplicatedChain.extend(reversed(tempChain))

			for i in duplicatedChain:
				updatedName = i.replace(jointNameSpace+ '1', mode + jointNameSpace )
				newName = cmds.rename(i, updatedName)
				if mode == '_FK':
					armChain_FK.append(newName)
				if mode == '_IK':
					armChain_IK.append(newName)
		chains = []

		return armChain, armChain_FK, armChain_IK

	def makeIK(self, ikChain, side):
		ikCtrls = []
		ikChainLength = len(ikChain)
		ikName = None
		if 'arm' in ikChain[0]:
			ikName = str(side) + 'arm'
		elif 'leg' in ikChain[0]:
			ikName = str(side) + 'leg'

		ikhandle = cmds.ikHandle(sj=ikChain[0],ee=ikChain[ikChainLength -1 ], sol='ikRPsolver',n=ikName)[0]
		ikCtrl = self.createCtrls(ikName, ikhandle, '_IK', False)
		middleIndex = ikChainLength - 2
		poleTarget = self.createCtrls(ikName,ikChain[middleIndex], '_PT' , True)[0]
		settingsCtrl = self.createCtrls(ikName, ikChain[ikChainLength-1],'_switch', False)

		

		if self.main_axis == "Y":
				cmds.move(0, 0, -30, poleTarget, ls=True, r=True)
				cmds.move(0,0,-5,settingsCtrl, r=True)
		elif self.main_axis == "X":
			cmds.move(0, -30, 0, poleTarget, ls=True, r=True)
		elif self.main_axis == "Z":
			cmds.move(-30, 0, 0, poleTarget, ls=True, r=True)
		cmds.poleVectorConstraint(poleTarget, ikhandle)
		cmds.parent(ikhandle, ikCtrl)
		ikCtrls.append(ikCtrl)
		ikCtrls.append(poleTarget)
		ikCtrls.append(settingsCtrl)
		return ikCtrls
		
		

	def makeFK(self,fkChain):
		fkCtrls = []
		for i in fkChain:
			current_name = str(i).replace(self.joint_nameSpace,"")
			print(current_name)
			currentCtrl = self.createCtrls(current_name,i, '', False)
			fkCtrls.append(currentCtrl)
		return fkCtrls


	def createCtrls(self,name,placement, type, getMaster):
		rotateAmount = None
		masterGroup = cmds.group(empty=True, name=name + type + self.group_nameSpace)
		locator = cmds.spaceLocator(name=name + type + self.offset_nameSpace )[0]
		ctrl = cmds.circle(name=name + type + self.control_nameSpace, radius=2)[0]

		if self.negative == True:
			rotateAmount = 90
		else:
			rotateAmount = -90

		if self.main_axis == "Y":
			cmds.rotate(rotateAmount, 0, 0, ctrl)
		elif self.main_axis == "X":
			cmds.rotate(0, rotateAmount, 0, ctrl)
		elif self.main_axis == "Z":
			cmds.rotate(0, rotateAmount, 0, ctrl)
		cmds.makeIdentity( ctrl,apply=True, r=1)
		cmds.delete(ctrl, ch=True)

		cmds.parent(locator, masterGroup)
		cmds.parent(ctrl, locator)

		cmds.delete(cmds.parentConstraint(placement, masterGroup, maintainOffset=False))
		if getMaster == True: 
			return [ctrl, masterGroup]
		return ctrl

	def setupNodes(self):
		baseChain, FKChain, IKChain = self.duplicateJoints()
		ikCtrls = self.makeIK(IKChain, 'l_')
		fkCtrls = self.makeFK(FKChain)
		ikCtrl = ikCtrls[0]
		poleTarget = ikCtrls[1]
		ikSetting = ikCtrls[2]
		
		cmds.addAttr(ikSetting, longName ='IkFkSwitch', attributeType="double", min=0, max=1, defaultValue=0, keyable=True)

		reverseNode = cmds.createNode('reverse', n='ikFk_VIS_reverse')
		cmds.connectAttr(ikSetting + '.IkFkSwitch', reverseNode + '.inputX')
		cmds.connectAttr(reverseNode + '.outputX', ikCtrl + '.visibility')
		cmds.connectAttr(reverseNode + '.outputX', poleTarget + '.visibility')

		for ctrls in fkCtrls:
			cmds.connectAttr(ikSetting + '.IkFkSwitch', ctrls + '.visibility')
		for baseChain, FKChain, IKChain, fkCtrls in zip(baseChain, FKChain, IKChain, fkCtrls):
			
			switchName = str(baseChain).replace('_JNT', '_Switch')
			switch = cmds.createNode('blendColors', n=switchName)
			cmds.connectAttr(ikSetting + '.IkFkSwitch', switch +'.blender')
			cmds.connectAttr( FKChain + '.rotate', switch + '.color1')
			cmds.connectAttr( IKChain + '.rotate', switch + '.color2')
			cmds.connectAttr(switch + '.output', baseChain +'.rotate')

	def constrainCtrls(self):
		self.parentedStatus = True
		print(self.allCtrlRelationships)
		for index in self.allCtrlRelationships:
			parentCtrl = index[0]
			currentCtrl = index[1]
			currentMasterGroup = index[2]
			currentJoint = index[3]
			print(index)
			print(parentCtrl)
			if parentCtrl:
				if self.parentType == 'Constrain':
							cmds.parentConstraint(parentCtrl, currentMasterGroup, maintainOffset=True)
							
				elif self.parentType == 'Parent':
					cmds.parent(currentMasterGroup, parentCtrl)

				if self.jointFollow == True:
					cmds.parentConstraint(currentCtrl, currentJoint, maintainOffset= True)








class P_mayaRigifyUI(object):
	def __init__(self):

		self.rigTools= P_mayaRigify(self)
		
		self.window = "P_mayaRigify"
		self.title = "Maya Rigify"
		self.size = (400, 400)
		
		#close old window is open
		if cmds.window(self.window, exists = True):
			cmds.deleteUI(self.window, window=True)
			
		#create new window
		self.window = cmds.window(self.window, title=self.title, widthHeight=self.size)
		
		cmds.columnLayout()
		cmds.text("Eazy Rig")
		cmds.separator(height=25)
		cmds.rowColumnLayout(numberOfColumns=2)
		
		cmds.text("joints name space")
		self.jointName = cmds.textField(editable=True,placeholderText="_JNT")
		cmds.text("controls name space")
		self.ctrlName = cmds.textField(editable=True,placeholderText="_CTRL")
		cmds.text("offset name space")
		self.offsetName = cmds.textField(editable=True,placeholderText="_Offset")
		cmds.text("group offset name space")
		self.groupName = cmds.textField(editable=True,placeholderText="_OffsetGRP")
		
		cmds.text("Axis")
		self.mainAxis = cmds.optionMenu()
		cmds.menuItem(label='Y')
		cmds.menuItem(label='X')
		cmds.menuItem(label='Z')
		
		cmds.text('negative')
		self.isNegative = cmds.checkBox(label='')
		
		cmds.text("Parent")
		self.parentType = cmds.optionMenu()
		cmds.menuItem(label='Parent')
		cmds.menuItem(label='Constrain')
		cmds.menuItem(label='None')
		
		cmds.text('joint parent?')
		self.jointParent = cmds.checkBox(label='')
		cmds.text('Control Size')
		self.ctrlSizeInput = cmds.floatSliderGrp(field=True, minValue=0, maxValue=20, fieldMinValue=0, fieldMaxValue=100, value=1)
		cmds.rowColumnLayout(numberOfColumns=1)
		cmds.button("Create Controls",aop=True,c=lambda *args: self.rigTools.createAllControls())
		cmds.button("Parent Controls and Joints ", aop=True, c=lambda *args: self.rigTools.constrainCtrls())
		cmds.button("Update Ctrl Size", aop=True, c=lambda *args: self.rigTools.scaleSelectedControls())

		cmds.separator(height=25)
		cmds.button("make IK arm", aop=True, c=lambda *args: self.rigTools.setupNodes())

		cmds.showWindow()

	def updateUiInputValues(self):
		updatedVariables = []
		updatedVariables.append(cmds.textField(self.jointName,q=True, text=True))
		updatedVariables.append(cmds.textField(self.ctrlName,q=True, text=True))
		updatedVariables.append(cmds.textField(self.offsetName,q=True, text=True))
		updatedVariables.append(cmds.textField(self.groupName,q=True, text=True))
		updatedVariables.append(cmds.optionMenu(self.mainAxis,q=True, value=True))
		updatedVariables.append(cmds.checkBox(self.isNegative, q=True, value=True))
		updatedVariables.append(cmds.optionMenu(self.parentType, q=True, value=True))
		updatedVariables.append(cmds.checkBox(self.jointParent, q=True, value=True))
		updatedVariables.append(cmds.floatSliderGrp(self.ctrlSizeInput, q=True, value=True))

		return updatedVariables
P_mayaRigifyUI()
